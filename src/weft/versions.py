"""Derive the version of each recorded ref from the commit it resolves to (decision 0010).

Each ref is derived with the configuration and the project's policy shapes as
they are at the ref's commit. When the commit holds no configuration file at
the project's configuration path, the working tree's configuration and policy
shapes are used, and the version records it.
"""

from __future__ import annotations

import os
from collections.abc import Iterable, Sequence
from pathlib import Path

from rdflib import Graph

from weft.configuration import (
    Configuration,
    ConfigurationError,
    RecordedRef,
    parse_configuration,
    shapes_setting,
)
from weft.holons import Version
from weft.normative import derive, element_iris
from weft.projection import project
from weft.refs import (
    FILE_MODES,
    RefError,
    file_at,
    files_at,
    index_modes,
    matches,
    resolve,
    sources_at,
    top_level,
    utf8,
)
from weft.toolkit import export_texts


def working_tree_spelling(top: Path, path: str) -> str | None:
    """Return ``path`` as the names of the working tree's entries spell it.

    Each ``/``-separated segment of ``path``, relative to ``top``, is matched
    against the names ``os.listdir`` gives for its parent directory, exactly
    or else by case folding.

    Returns:
        The ``/``-separated path the entries spell, which differs from
        ``path`` only in letter case, or ``None`` when a segment matches no
        entry's name.
    """
    parent = top
    spelled: list[str] = []
    for segment in path.split("/"):
        names = os.listdir(parent)
        folded = [name for name in names if name.casefold() == segment.casefold()]
        name = segment if segment in names else folded[0] if len(folded) == 1 else None
        if name is None:
            return None
        spelled.append(name)
        parent = parent / name
    return "/".join(spelled)


def configuration_path(root: Path, configuration_file: str | Path) -> str:
    """Return the ``/``-separated path of the project's ``weft.toml`` from the top level.

    Args:
        root: A directory inside the project's git working tree.
        configuration_file: The path of the working tree's ``weft.toml``,
            absolute or relative to the top level of the repository.

    Returns:
        The path the file has in the working tree, relative to its top level.

    Raises:
        weft.refs.RefError: ``root`` is not in a git working tree, or
            ``configuration_file`` names no regular file inside it, or names
            one only in a letter case other than its entries' names; the
            message names ``configuration_file``.
    """
    top = top_level(root).resolve()
    given = Path(configuration_file)
    candidate = given if given.is_absolute() else top / given
    located = candidate.parent.resolve() / candidate.name
    if not located.is_relative_to(top) or located.is_symlink() or not located.is_file():
        raise RefError(
            f"the configuration file {str(configuration_file)!r} is not a regular file in "
            f"the working tree at {top}; a relative path is read from that top level"
        )
    path = located.relative_to(top).as_posix()
    spelled = working_tree_spelling(top, path)
    if spelled != path:
        actual = f"spelled {spelled}" if spelled else "spelled otherwise"
        raise RefError(
            f"the configuration file {str(configuration_file)!r} is {actual} in the working "
            f"tree at {top}; git reads a commit's paths only in their exact letter case"
        )
    return path


def configuration_at(
    root: Path, commit: str, configuration_file: str | Path, libraries: Sequence[Path] = ()
) -> Configuration | None:
    """Return the project's configuration as it is at ``commit``.

    Args:
        root: A directory inside the project's git working tree.
        commit: The commit to read.
        configuration_file: The path of the working tree's ``weft.toml``, as
            :func:`configuration_path` takes it. The file is read at
            ``commit`` at the path it has in the working tree.
        libraries: The configuration files of the library packages the
            project uses, read from the installed package, as
            ``weft.configuration.read_configuration`` takes them.

    Returns:
        The configuration, or ``None`` when the tree of ``commit`` holds no
        file at that path.

    Raises:
        weft.refs.RefError: ``configuration_file`` names no file in the
            working tree, the commit cannot be read, or the entry at
            ``commit`` is not a regular file or not UTF-8.
        weft.configuration.ConfigurationError: The configuration is invalid; the
            message names the file as ``{commit}:{path}``.
    """
    path = configuration_path(root, configuration_file)
    data = file_at(root, commit, path)
    if data is None:
        return None
    name = f"{commit}:{path}"
    return parse_configuration(
        (name, utf8(data, name)),
        *((str(path), path.read_text(encoding="utf-8")) for path in libraries),
    )


def parsed_shapes(files: Iterable[tuple[str, bytes]]) -> Graph:
    """Return the union of Turtle files, each given as ``(name, contents)``.

    Raises:
        weft.configuration.ConfigurationError: A file is not Turtle; the message
            names it and the setting that selects it.
    """
    graph = Graph()
    for name, data in files:
        try:
            graph.parse(data=data, format="turtle", publicID=name)
        except Exception as error:
            raise ConfigurationError(
                f"{name}, which {shapes_setting()} selects, is not Turtle: {error}"
            ) from error
    return graph


def working_tree_files(root: Path, patterns: Sequence[str]) -> list[tuple[str, bytes]]:
    """Return the tracked files ``patterns`` select, with their working tree contents.

    Patterns are relative to the top level of the working tree and matched as
    ``weft.refs.matches`` states, against the paths the index holds, so an
    untracked or ignored file is never selected.

    Raises:
        weft.refs.RefError: ``root`` is not in a git working tree; no
            pattern selects a file; or a selected file is not a regular file
            in the index, is a symbolic link or lies under one in the working
            tree, is missing from the working tree, or is not a regular file
            there.
    """
    top = top_level(root).resolve()
    modes = index_modes(root)
    paths = sorted(path for path in modes if any(matches(path, pattern) for pattern in patterns))
    if not paths:
        raise RefError(f"no tracked file in the working tree at {top} matches {list(patterns)}")
    for path in paths:
        located = top / path
        if modes[path] not in FILE_MODES:
            raise RefError(
                f"{path} in the working tree at {top} is not a regular file "
                f"(index mode {modes[path]})"
            )
        if located.resolve() != located:
            raise RefError(
                f"{path} in the working tree at {top} is a symbolic link or lies under one"
            )
        if not os.path.lexists(located):
            raise RefError(f"{path} is tracked but missing from the working tree at {top}")
        if not located.is_file():
            raise RefError(f"{path} in the working tree at {top} is not a regular file")
    return [(path, (top / path).read_bytes()) for path in paths]


def policy_at(root: Path, commit: str | None, configuration: Configuration) -> Graph | None:
    """Return the project's policy shapes that ``configuration`` selects.

    Args:
        root: A directory inside the project's git working tree.
        commit: The commit to read the shapes at, or ``None`` to read them from
            the working tree.
        configuration: The configuration whose ``shapes`` patterns select the files.

    Returns:
        The union of the selected Turtle files, or ``None`` when the
        configuration selects none.

    Raises:
        weft.refs.RefError: A file cannot be read, or no pattern selects one.
        weft.configuration.ConfigurationError: A selected file is not Turtle.
    """
    if not configuration.shapes:
        return None
    if commit is None:
        return parsed_shapes(working_tree_files(root, configuration.shapes))
    return parsed_shapes(files_at(root, commit, configuration.shapes))


def derive_version(
    root: Path,
    ref: RecordedRef,
    commit: str,
    patterns: Sequence[str],
    library: Path,
    configuration: Configuration,
    configuration_file: str | Path,
    packaged: Iterable[tuple[str, str]] = (),
    libraries: Sequence[Path] = (),
) -> Version:
    """Derive the normative graph and the projection of the project's sources at ``commit``.

    The derivation uses the configuration and the policy shapes at
    ``commit``, or, when ``commit`` holds no file at ``configuration_file``,
    ``configuration`` and the policy shapes it selects among the files the
    index tracks, read from the working tree.

    Args:
        root: The project's root directory, inside a git working tree.
        ref: The recorded ref ``commit`` resolved from.
        commit: The full hash of the commit to read the sources at.
        patterns: The patterns that select the project's sources, as
            ``weft.refs.sources_at`` reads them.
        library: The standard library directory.
        configuration: The project's configuration, read from the working tree.
        configuration_file: The path of the working tree's ``weft.toml``, as
            :func:`configuration_path` takes it.
        packaged: Library packages the Weft package ships, as for
            ``weft.toolkit.export``.
        libraries: The configuration files of the library packages the
            project uses, as for :func:`configuration_at`.

    Returns:
        The version of ``ref`` at ``commit``.

    Raises:
        weft.refs.RefError: ``configuration_file`` names no file in the
            working tree, the sources, the configuration, or the policy
            shapes cannot be read at ``commit``, or the policy shapes cannot
            be read from the working tree, as :func:`working_tree_files`
            states.
        weft.toolkit.ToolkitError: The toolkit cannot export the sources.
        weft.configuration.ConfigurationError: The configuration at ``commit``
            is invalid, a base the derivation needs is not set, or a policy
            shapes file is not Turtle.
        weft.normative.DerivationError: The derivation fails.
    """
    own = configuration_at(root, commit, configuration_file, libraries)
    used = configuration if own is None else own
    configured_at = None if own is None else commit
    policy = policy_at(root, configured_at, used)
    exported = export_texts(sources_at(root, commit, patterns), library, packaged)
    normative = derive(exported.elements, used)
    iris = element_iris(exported.elements, used)
    projection = project(normative, exported.verdicts, iris, used.project_base())
    return Version(ref, commit, normative, projection, used, configured_at, policy)


def derive_versions(
    root: Path,
    configuration: Configuration,
    configuration_file: str | Path,
    patterns: Sequence[str],
    library: Path,
    packaged: Iterable[tuple[str, str]] = (),
    libraries: Sequence[Path] = (),
) -> list[Version]:
    """Derive every ref the configuration records, in the configuration's order.

    ``configuration`` is the project's configuration read from the working
    tree; its recorded refs are the refs derived. Every ref is resolved
    before any is derived, so a baseline tag that resolves to a commit other
    than the one the configuration records fails the derivation before the
    toolkit runs. The arguments and the other errors are those of
    :func:`derive_version`.

    Returns:
        One version per recorded ref.

    Raises:
        weft.refs.RefError: ``configuration_file`` names no file in the
            working tree, a ref does not resolve, or a tag resolves to a
            commit other than the one the configuration records.
    """
    packaged = list(packaged)
    path = configuration_path(root, configuration_file)
    commits = [(ref, resolve(root, ref)) for ref in configuration.refs]
    return [
        derive_version(
            root,
            ref,
            commit,
            patterns,
            library,
            configuration,
            path,
            packaged,
            libraries,
        )
        for ref, commit in commits
    ]
