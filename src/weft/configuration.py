"""A project's Weft configuration: the IRI bases of decision 0009.

A configuration file is TOML. A project's file names the project's base, and
the file shipped with a library package names that package's base::

    [project]
    base = "https://example.org/pump-system/"

    [library-package.PumpLibrary]
    base = "https://example.org/pump-library/"

    [key-kind.issue]
    base = "https://gitlab.example.org/pump/-/issues/"

A library package is keyed by its qualified name, and a key kind by the
prefix a trace key carries in the model (``issue:42``). Weft has no default base.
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
"""The name of a project's configuration file in its root directory."""

PROJECT_TABLE = "project"
LIBRARY_TABLE = "library-package"
KEY_KIND_TABLE = "key-kind"
KEY_KIND = re.compile(r"[A-Za-z][A-Za-z0-9_-]*")
BASE_KEY = "base"
EXCLUDED_IRI_CHARACTERS = frozenset('<>"{}|\\^`')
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


@dataclass(frozen=True)
class Configuration:
    """The IRI bases configured for one project and the library packages it uses."""

    base: str | None = None
    """The project's base, or ``None`` when no file sets it."""

    library_bases: Mapping[str, str] = field(default_factory=dict)
    """The base of each library package, keyed by qualified name."""

    key_bases: Mapping[str, str] = field(default_factory=dict)
    """The base of each key kind, keyed by the kind's name."""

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


def is_absolute_iri(value: str) -> bool:
    """Return whether ``value`` is an absolute IRI.

    A one-letter scheme is refused, because it is a Windows drive letter, and an
    ``http`` or ``https`` IRI needs a host.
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
            format does not define, holds an invalid base, or names a key kind
            outside ``[A-Za-z][A-Za-z0-9_-]*``; more than one file sets the
            project's base; or two files set different bases for one library
            package or one key kind.
    """
    base: str | None = None
    libraries: dict[str, str] = {}
    keys: dict[str, str] = {}
    for path in paths:
        try:
            document = tomllib.loads(path.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError as error:
            raise ConfigurationError(f"{path}: {error}") from error
        unknown = sorted(set(document) - {PROJECT_TABLE, LIBRARY_TABLE, KEY_KIND_TABLE})
        if unknown:
            raise ConfigurationError(f"{path}: unknown tables {unknown}")
        if PROJECT_TABLE in document:
            if base is not None:
                raise ConfigurationError(f"{path}: {project_setting()} is set in another file")
            base = table_base(document[PROJECT_TABLE], project_setting(), path)
        merge_bases(
            libraries, document.get(LIBRARY_TABLE, {}), LIBRARY_TABLE, library_setting, path
        )
        kinds = document.get(KEY_KIND_TABLE, {})
        merge_bases(keys, kinds, KEY_KIND_TABLE, key_kind_setting, path)
        invalid = sorted(kind for kind in kinds if not KEY_KIND.fullmatch(kind))
        if invalid:
            raise ConfigurationError(f"{path}: key kinds {invalid} do not match {KEY_KIND.pattern}")
    return Configuration(base, libraries, keys)
