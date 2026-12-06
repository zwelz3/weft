"""Derive the version of each recorded ref from the commit it resolves to (decision 0010).

The project's configuration is read from the working tree and applies to every
ref; each ref's sources are read from git at the ref's commit.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from pathlib import Path

from weft.configuration import Configuration, RecordedRef
from weft.holons import Version
from weft.normative import derive, element_iris
from weft.projection import project
from weft.refs import resolve, sources_at
from weft.toolkit import export_texts


def derive_version(
    root: Path,
    ref: RecordedRef,
    commit: str,
    patterns: Sequence[str],
    library: Path,
    configuration: Configuration,
    packaged: Iterable[tuple[str, str]] = (),
) -> Version:
    """Derive the normative graph and the projection of the project's sources at ``commit``.

    Args:
        root: The project's root directory, inside a git working tree.
        ref: The recorded ref ``commit`` resolved from.
        commit: The full hash of the commit to read the sources at.
        patterns: The patterns that select the project's sources, as
            ``weft.refs.sources_at`` reads them.
        library: The standard library directory.
        configuration: The project's configuration, read from the working tree.
        packaged: Library packages the Weft package ships, as for
            ``weft.toolkit.export``.

    Returns:
        The version of ``ref`` at ``commit``.

    Raises:
        weft.refs.RefError: The sources cannot be read at ``commit``.
        weft.toolkit.ToolkitError: The toolkit cannot export the sources.
        weft.configuration.ConfigurationError: A base the derivation needs is not set.
        weft.normative.DerivationError: The derivation fails.
    """
    exported = export_texts(sources_at(root, commit, patterns), library, packaged)
    normative = derive(exported.elements, configuration)
    iris = element_iris(exported.elements, configuration)
    projection = project(normative, exported.verdicts, iris, configuration.project_base())
    return Version(ref, commit, normative, projection)


def derive_versions(
    root: Path,
    configuration: Configuration,
    patterns: Sequence[str],
    library: Path,
    packaged: Iterable[tuple[str, str]] = (),
) -> list[Version]:
    """Derive every ref the configuration records, in the configuration's order.

    Every ref is resolved before any is derived, so a baseline tag that
    resolves to a commit other than the one the configuration records fails
    the derivation before the toolkit runs. The arguments and the other
    errors are those of :func:`derive_version`.

    Returns:
        One version per recorded ref.

    Raises:
        weft.refs.RefError: A ref does not resolve, or a tag resolves to a
            commit other than the one the configuration records.
    """
    packaged = list(packaged)
    commits = [(ref, resolve(root, ref)) for ref in configuration.refs]
    return [
        derive_version(root, ref, commit, patterns, library, configuration, packaged)
        for ref, commit in commits
    ]
