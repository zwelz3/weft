"""The SysML metaclasses of sysml-toolkit's JSON Schema, read from the installed package.

``data/sysml-metaclasses.json`` holds, for every metaclass in the
``SysML.schema.json`` the toolkit pins at the commit in ``toolkit/pins.toml``,
its ``$id`` and the range of each of its reference-valued properties.
``scripts/schema_table.py`` generates it.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cache
from importlib import resources

from rdflib import URIRef

TABLE = "sysml-metaclasses.json"


@dataclass(frozen=True)
class Metaclass:
    """One metaclass of the schema."""

    name: str
    """The metaclass name, the value of ``@type`` in the toolkit's JSON."""

    iri: URIRef
    """The metaclass's ``$id`` in the schema."""

    references: Mapping[str, str]
    """The range metaclass of each reference-valued property, by property name.

    A property absent here holds literals or is not a property of the metaclass.
    """


@dataclass(frozen=True)
class Metamodel:
    """The metaclass table and the provenance it records."""

    toolkit: str
    """The sysml-toolkit commit whose pinned schema the table was generated from."""

    schema_sha256: str
    """The SHA-256 of that schema file, with line ends folded to LF."""

    metaclasses: Mapping[str, Metaclass]
    """Every metaclass, by name."""


@cache
def load_metamodel() -> Metamodel:
    """Return the metaclass table shipped in the package."""
    text = resources.files("weft").joinpath("data", TABLE).read_text(encoding="utf-8")
    table = json.loads(text)
    return Metamodel(
        toolkit=table["toolkit"],
        schema_sha256=table["schema"]["sha256"],
        metaclasses={
            name: Metaclass(name, URIRef(row["id"]), row["references"])
            for name, row in table["metaclasses"].items()
        },
    )
