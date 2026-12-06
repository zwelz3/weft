"""Resolve a project's recorded refs and read its sources at a commit, from a git checkout.

Every read goes through the ``git`` executable against the local repository,
so no step makes a network request (AGENTS.md rule 9).
"""

from __future__ import annotations

import subprocess
from collections.abc import Sequence
from fnmatch import fnmatchcase
from pathlib import Path

from weft.configuration import COMMIT_KEY, TAG_TABLE, RecordedRef, ref_setting


class RefError(ValueError):
    """A recorded ref cannot be read from the checkout, or a baseline tag resolves elsewhere."""


def git(root: Path, *arguments: str) -> bytes:
    """Return the standard output of ``git -C root <arguments>``.

    Raises:
        RefError: ``git`` is not on the path, or exits with a nonzero status;
            the message holds its standard error.
    """
    try:
        completed = subprocess.run(
            ["git", "-C", str(root), *arguments], capture_output=True, check=False
        )
    except FileNotFoundError as error:
        raise RefError("git is not on the path") from error
    if completed.returncode != 0:
        stderr = completed.stderr.decode("utf-8", errors="replace").strip()
        raise RefError(f"git {' '.join(arguments)} failed in {root}: {stderr}")
    return completed.stdout


def resolve(root: Path, ref: RecordedRef) -> str:
    """Return the full hash of the commit ``ref`` resolves to in the checkout at ``root``.

    Raises:
        RefError: The ref does not resolve to a commit, or it is a tag whose
            configuration records another commit; the message names the
            ref, and for a tag the setting, the recorded commit, and the
            commit the tag resolves to.
    """
    try:
        output = git(root, "rev-parse", "--verify", "--quiet", f"{ref.full_name}^{{commit}}")
    except RefError as error:
        raise RefError(f"{ref.full_name} does not resolve to a commit in {root}") from error
    commit = output.decode("ascii").strip()
    if ref.commit is not None and commit != ref.commit:
        raise RefError(
            f"{ref_setting(TAG_TABLE, ref.name, COMMIT_KEY)} records {ref.commit}, "
            f"but {ref.full_name} resolves to {commit}"
        )
    return commit


def matches(path: str, pattern: str) -> bool:
    """Return whether ``path`` matches ``pattern`` segment by segment.

    Both are ``/``-separated; each segment of ``pattern`` is an
    :func:`fnmatch.fnmatchcase` pattern, so ``*`` never matches a ``/``.
    """
    segments, wanted = path.split("/"), pattern.split("/")
    return len(segments) == len(wanted) and all(map(fnmatchcase, segments, wanted))


def source_text(blob: bytes, name: str) -> str:
    """Return a source's text as ``weft.toolkit.export`` reads a file.

    The text is decoded as UTF-8 without a leading byte order mark, and its
    line ends are folded to LF.

    Raises:
        RefError: The blob is not UTF-8.
    """
    try:
        text = blob.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise RefError(f"{name} is not UTF-8") from error
    return text.replace("\r\n", "\n").replace("\r", "\n")


def sources_at(root: Path, commit: str, patterns: Sequence[str]) -> list[tuple[str, str]]:
    """Return the project's sources as they are at ``commit``.

    Args:
        root: The project's root directory, inside a git working tree.
        commit: The commit to read.
        patterns: ``/``-separated patterns, relative to ``root``, that select
            the project's source files, such as ``models/*.sysml``.

    Returns:
        ``(source name, text)`` pairs in name order, each named by its path
        relative to ``root``, for ``weft.toolkit.export_texts``.

    Raises:
        RefError: ``root`` is not in a git working tree, the commit cannot be
            read, a selected file is not UTF-8, or no pattern selects a file.
    """
    prefix = git(root, "rev-parse", "--show-prefix").decode("utf-8").strip()
    listing = git(root, "ls-tree", "-r", "-z", "--name-only", "--full-tree", commit)
    paths = [path.decode("utf-8") for path in listing.split(b"\0") if path]
    names = sorted(
        path[len(prefix) :]
        for path in paths
        if path.startswith(prefix) and any(matches(path[len(prefix) :], p) for p in patterns)
    )
    if not names:
        raise RefError(f"no file at {commit} under {root} matches {list(patterns)}")
    return [
        (name, source_text(git(root, "cat-file", "blob", f"{commit}:{prefix}{name}"), name))
        for name in names
    ]
