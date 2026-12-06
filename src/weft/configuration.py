"""A project's Weft configuration: the IRI bases of decision 0009.

A configuration file is TOML. A project's file names the project's base, and
the file shipped with a library package names that package's base::

    [project]
    base = "https://example.org/pump-system/"

    [library-package.PumpLibrary]
    base = "https://example.org/pump-library/"

    [key-kind.issue]
    base = "https://gitlab.example.org/pump/-/issues/"

A project's file can also name the project's repository and record the git
refs whose versions the model holon describes (decision 0010)::

    [project]
    base = "https://example.org/pump-system/"
    repository = "https://gitlab.example.org/pump"

    [branch.main]
    current = true

    [tag.baseline-1]
    commit = "0123456789abcdef0123456789abcdef01234567"

A library package is keyed by its qualified name, a key kind by the prefix a
trace key carries in the model (``issue:42``), and a recorded ref by its name
without ``refs/heads/`` or ``refs/tags/``. Weft has no default base.
"""

from __future__ import annotations

import re
import tomllib
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

CONFIGURATION_FILE = "weft.toml"
"""The name of a project's configuration file; :func:`read_configuration` takes its path."""

PROJECT_TABLE = "project"
LIBRARY_TABLE = "library-package"
KEY_KIND_TABLE = "key-kind"
BRANCH_TABLE = "branch"
TAG_TABLE = "tag"
REF_TABLES = (BRANCH_TABLE, TAG_TABLE)
KEY_KIND = re.compile(r"[A-Za-z][A-Za-z0-9_-]*")
BASE_KEY = "base"
REPOSITORY_KEY = "repository"
CURRENT_KEY = "current"
COMMIT_KEY = "commit"
COMMIT = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
EXCLUDED_IRI_CHARACTERS = frozenset('<>"{}|\\^`')
REF_NAME_EXCLUDED_CHARACTERS = frozenset("~^:?*[\\ \x7f") | {chr(code) for code in range(0x20)}
REF_NAME_EXCLUDED_SEQUENCES = ("..", "@{", "//")
HOST_SCHEMES = frozenset({"http", "https"})


class ConfigurationError(ValueError):
    """A configuration file is malformed, or a setting a derivation needs is missing."""


def project_setting() -> str:
    """Return the dotted TOML key of the project's base."""
    return f"{PROJECT_TABLE}.{BASE_KEY}"


def library_setting(package: str) -> str:
    """Return the dotted TOML key of a library package's base."""
    return f'{LIBRARY_TABLE}."{package}".{BASE_KEY}'


def key_kind_setting(kind: str) -> str:
    """Return the dotted TOML key of a key kind's base."""
    return f'{KEY_KIND_TABLE}."{kind}".{BASE_KEY}'


def repository_setting() -> str:
    """Return the dotted TOML key of the project's repository."""
    return f"{PROJECT_TABLE}.{REPOSITORY_KEY}"


def ref_setting(table: str, name: str, key: str) -> str:
    """Return the dotted TOML key ``key`` of the recorded branch or tag ``name``."""
    return f'{table}."{name}".{key}'


def is_ref_name(name: str, table: str) -> bool:
    """Return whether ``name`` is a name ``git branch`` or ``git tag`` (``table``) creates.

    That is, ``git check-ref-format`` accepts ``refs/heads/{name}`` for a
    branch or ``refs/tags/{name}`` for a tag, ``name`` does not begin with
    ``-``, and a branch is not named ``HEAD``.
    """
    if not name or name.startswith("-") or (table == BRANCH_TABLE and name == "HEAD"):
        return False
    if name.startswith("/") or name.endswith(("/", ".")):
        return False
    if any(sequence in name for sequence in REF_NAME_EXCLUDED_SEQUENCES):
        return False
    if any(character in REF_NAME_EXCLUDED_CHARACTERS for character in name):
        return False
    return not any(
        component.startswith(".") or component.endswith(".lock") for component in name.split("/")
    )


@dataclass(frozen=True)
class RecordedRef:
    """A git branch or tag whose version the model holon describes (decision 0010)."""

    kind: str
    """``"branch"`` or ``"tag"``, the configuration table that records the ref."""
    name: str
    """The ref's name without ``refs/heads/`` or ``refs/tags/``."""
    commit: str | None = None
    """The commit a tag, which is a baseline, must resolve to; ``None`` for a branch."""
    current: bool = False
    """Whether the configuration marks this ref current."""

    @property
    def full_name(self) -> str:
        """Return the ref's full name, ``refs/heads/{name}`` or ``refs/tags/{name}``."""
        return f"refs/{'heads' if self.kind == BRANCH_TABLE else 'tags'}/{self.name}"


@dataclass(frozen=True)
class Configuration:
    """The IRI bases configured for one project and the library packages it uses."""

    base: str | None = None
    """The project's base, or ``None`` when no file sets it."""

    library_bases: Mapping[str, str] = field(default_factory=dict)
    """The base of each library package, keyed by qualified name."""

    key_bases: Mapping[str, str] = field(default_factory=dict)
    """The base of each key kind, keyed by the kind's name."""

    repository: str | None = None
    """The IRI of the project's repository, or ``None`` when no file sets it."""

    refs: tuple[RecordedRef, ...] = ()
    """The recorded refs, branches before tags, each in name order."""

    def project_base(self) -> str:
        """Return the project's base.

        Raises:
            ConfigurationError: No base is configured; the message names the setting.
        """
        if self.base is None:
            raise ConfigurationError(f"{project_setting()} is not set; Weft has no default base")
        return self.base

    def library_base(self, package: str) -> str:
        """Return the base of the library package with qualified name ``package``.

        Raises:
            ConfigurationError: No base is configured for the package; the message
                names the setting.
        """
        try:
            return self.library_bases[package]
        except KeyError:
            raise ConfigurationError(
                f"{library_setting(package)} is not set; library package {package} has no "
                "base, and Weft has no default base"
            ) from None

    def key_base(self, kind: str) -> str:
        """Return the base trace keys of kind ``kind`` resolve under.

        Raises:
            ConfigurationError: No base is configured for the kind; the message
                names the setting.
        """
        try:
            return self.key_bases[kind]
        except KeyError:
            raise ConfigurationError(
                f"{key_kind_setting(kind)} is not set; trace keys of kind {kind!r} "
                "resolve to no IRI"
            ) from None

    def repository_iri(self) -> str:
        """Return the IRI of the project's repository.

        Raises:
            ConfigurationError: No repository is configured; the message names the setting.
        """
        if self.repository is None:
            raise ConfigurationError(f"{repository_setting()} is not set")
        return self.repository

    def current_ref(self) -> RecordedRef:
        """Return the recorded ref the configuration marks current.

        Raises:
            ConfigurationError: No recorded ref is marked current.
        """
        for ref in self.refs:
            if ref.current:
                return ref
        raise ConfigurationError("no recorded ref is marked current")


def is_absolute_iri(value: str) -> bool:
    """Return whether ``value`` is an absolute IRI.

    A one-letter scheme is refused, and an ``http`` or ``https`` IRI needs a host.
    """
    parts = urlsplit(value)
    return (
        len(parts.scheme) > 1
        and (parts.scheme not in HOST_SCHEMES or bool(parts.netloc))
        and not any(
            character.isspace()
            or character in EXCLUDED_IRI_CHARACTERS
            or not character.isprintable()
            for character in value
        )
    )


def checked_base(value: Any, setting: str, path: Path) -> str:
    """Return ``value`` if it is an absolute IRI that ends in ``/`` or ``#``.

    Raises:
        ConfigurationError: The value is not such an IRI.
    """
    if not isinstance(value, str) or not is_absolute_iri(value) or not value.endswith(("/", "#")):
        raise ConfigurationError(
            f"{path}: {setting} must be an absolute IRI ending in '/' or '#', not {value!r}"
        )
    return value


def table_base(table: Any, setting: str, path: Path) -> str:
    """Return the base a configuration table holds.

    Raises:
        ConfigurationError: The table is not a table, holds a key other than
            ``base``, or holds no valid base.
    """
    prefix = setting.rsplit(".", 1)[0]
    if not isinstance(table, dict):
        raise ConfigurationError(f"{path}: {prefix} must be a table")
    unknown = sorted(set(table) - {BASE_KEY})
    if unknown:
        raise ConfigurationError(f"{path}: {prefix} has unknown keys {unknown}")
    if BASE_KEY not in table:
        raise ConfigurationError(f"{path}: {setting} is not set")
    return checked_base(table[BASE_KEY], setting, path)


def project_table(table: Any, path: Path) -> tuple[str, str | None]:
    """Return the base and the repository the ``[project]`` table holds.

    Raises:
        ConfigurationError: The table is not a table, holds a key other than
            ``base`` and ``repository``, holds no valid base, or holds a
            repository that is not an absolute IRI.
    """
    if not isinstance(table, dict):
        raise ConfigurationError(f"{path}: {PROJECT_TABLE} must be a table")
    unknown = sorted(set(table) - {BASE_KEY, REPOSITORY_KEY})
    if unknown:
        raise ConfigurationError(f"{path}: {PROJECT_TABLE} has unknown keys {unknown}")
    if BASE_KEY not in table:
        raise ConfigurationError(f"{path}: {project_setting()} is not set")
    base = checked_base(table[BASE_KEY], project_setting(), path)
    repository = table.get(REPOSITORY_KEY)
    if repository is not None and not (isinstance(repository, str) and is_absolute_iri(repository)):
        raise ConfigurationError(
            f"{path}: {repository_setting()} must be an absolute IRI, not {repository!r}"
        )
    return base, repository


def recorded_refs(document: Mapping[str, Any], path: Path) -> list[RecordedRef]:
    """Return the refs the ``[branch.<name>]`` and ``[tag.<name>]`` tables of one file record.

    Raises:
        ConfigurationError: A table is not a table, is named with a name
            :func:`is_ref_name` refuses, holds a key other than ``current``
            (and ``commit`` for a tag), has a ``current`` that is not a
            boolean, or is a tag without a ``commit`` that is a full lowercase
            hexadecimal hash.
    """
    refs = []
    for table in REF_TABLES:
        entries = document.get(table, {})
        if not isinstance(entries, dict):
            raise ConfigurationError(f"{path}: {table} must be a table")
        allowed = {CURRENT_KEY, COMMIT_KEY} if table == TAG_TABLE else {CURRENT_KEY}
        for name, entry in sorted(entries.items()):
            prefix = f'{table}."{name}"'
            if not is_ref_name(name, table):
                raise ConfigurationError(
                    f"{path}: {prefix} does not name a {table} git can create "
                    "(git check-ref-format)"
                )
            if not isinstance(entry, dict):
                raise ConfigurationError(f"{path}: {prefix} must be a table")
            unknown = sorted(set(entry) - allowed)
            if unknown:
                raise ConfigurationError(f"{path}: {prefix} has unknown keys {unknown}")
            current = entry.get(CURRENT_KEY, False)
            if not isinstance(current, bool):
                raise ConfigurationError(
                    f"{path}: {ref_setting(table, name, CURRENT_KEY)} must be a boolean"
                )
            commit = entry.get(COMMIT_KEY)
            if table == TAG_TABLE and not (isinstance(commit, str) and COMMIT.fullmatch(commit)):
                raise ConfigurationError(
                    f"{path}: {ref_setting(table, name, COMMIT_KEY)} must be the full "
                    f"lowercase hash of a commit, not {commit!r}"
                )
            refs.append(RecordedRef(table, name, commit, current))
    return refs


def checked_current(refs: list[RecordedRef], path: Path) -> None:
    """Refuse recorded refs of which none, or more than one, is marked current.

    Raises:
        ConfigurationError: Refs are recorded and not exactly one is marked current.
    """
    current = [ref_setting(ref.kind, ref.name, CURRENT_KEY) for ref in refs if ref.current]
    if refs and len(current) != 1:
        raise ConfigurationError(
            f"{path}: exactly one recorded ref must be marked current; "
            f"marked by: {', '.join(current) or 'none'}"
        )


def merge_bases(
    bases: dict[str, str], tables: Any, table: str, setting: Callable[[str], str], path: Path
) -> None:
    """Add the base of each entry of one table of named bases to ``bases``.

    Raises:
        ConfigurationError: The table is not a table of valid bases, or names an
            entry ``bases`` already holds with a different base.
    """
    if not isinstance(tables, dict):
        raise ConfigurationError(f"{path}: {table} must be a table")
    for name, entry in tables.items():
        base = table_base(entry, setting(name), path)
        if bases.setdefault(name, base) != base:
            raise ConfigurationError(
                f"{path}: {setting(name)} differs from its value in another file"
            )


def read_configuration(*paths: Path) -> Configuration:
    """Read and combine configuration files.

    Args:
        paths: A project's configuration file and the files shipped with the
            library packages it uses, in any order, among them
            ``weft.profile.CONFIGURATION`` when the project imports the profile.

    Returns:
        The combined configuration.

    Raises:
        ConfigurationError: A file is not valid TOML, holds a table or key this
            format does not define, holds an invalid base or repository, names
            a key kind outside ``[A-Za-z][A-Za-z0-9_-]*``, records a ref
            malformed as :func:`recorded_refs` states, records refs without a
            ``[project]`` table, or records refs of which not exactly one is
            marked current; more than one file sets the project's base; or two
            files set different bases for one library package or one key kind.
    """
    base: str | None = None
    repository: str | None = None
    libraries: dict[str, str] = {}
    keys: dict[str, str] = {}
    refs: list[RecordedRef] = []
    for path in paths:
        try:
            document = tomllib.loads(path.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError as error:
            raise ConfigurationError(f"{path}: {error}") from error
        unknown = sorted(
            set(document) - {PROJECT_TABLE, LIBRARY_TABLE, KEY_KIND_TABLE, *REF_TABLES}
        )
        if unknown:
            raise ConfigurationError(f"{path}: unknown tables {unknown}")
        if PROJECT_TABLE in document:
            if base is not None:
                raise ConfigurationError(f"{path}: {project_setting()} is set in another file")
            base, repository = project_table(document[PROJECT_TABLE], path)
        file_refs = recorded_refs(document, path)
        if file_refs and PROJECT_TABLE not in document:
            raise ConfigurationError(
                f"{path}: {BRANCH_TABLE} and {TAG_TABLE} tables belong in the file "
                f"that holds the {PROJECT_TABLE} table"
            )
        checked_current(file_refs, path)
        refs.extend(file_refs)
        merge_bases(
            libraries, document.get(LIBRARY_TABLE, {}), LIBRARY_TABLE, library_setting, path
        )
        kinds = document.get(KEY_KIND_TABLE, {})
        merge_bases(keys, kinds, KEY_KIND_TABLE, key_kind_setting, path)
        invalid = sorted(kind for kind in kinds if not KEY_KIND.fullmatch(kind))
        if invalid:
            raise ConfigurationError(f"{path}: key kinds {invalid} do not match {KEY_KIND.pattern}")
    return Configuration(base, libraries, keys, repository, tuple(refs))
