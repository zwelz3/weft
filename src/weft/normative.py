"""Derive the normative graph from sysml-toolkit's full interchange JSON.

``docs/graph-contract.md`` states the mapping this module implements: the IRIs
it mints, the triples it emits, and the range of each property.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from rdflib import RDF, BNode, Graph, Literal, URIRef
from rdflib.collection import Collection
from rdflib.term import Node

from weft.configuration import Configuration
from weft.metamodel import Metaclass, Metamodel, load_metamodel
from weft.vocabulary import TOOLKIT_PROPERTY

Element = Mapping[str, Any]

STANDARD_LIBRARY = "urn:uuid:"
"""The IRI prefix of a standard-library element, whose UUID is OMG's identifier."""

REQUIREMENT_METACLASSES = frozenset(
    {"RequirementUsage", "RequirementDefinition", "ConcernUsage", "ConcernDefinition"}
)
ORDERED_PROPERTIES = frozenset({"ownedRelationship"})
UNMAPPED_KEYS = frozenset({"@id", "@type", "elementId", "aliasIds"})
NAME_CHARACTERS = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-")


class DerivationError(ValueError):
    """The toolkit's JSON cannot be mapped to the graph contract."""


def escape_name(name: str) -> str:
    """Return ``name`` with each character outside ``[A-Za-z0-9_-]`` percent-escaped as UTF-8."""
    return "".join(
        character
        if character in NAME_CHARACTERS
        else "".join(f"%{byte:02X}" for byte in character.encode("utf-8"))
        for character in name
    )


def is_reference(value: Any) -> bool:
    """Return whether a JSON value is a reference, an object carrying ``@id``."""
    return isinstance(value, dict) and "@id" in value


def library_packages(elements: Iterable[Element]) -> list[str]:
    """Return the qualified names of the library packages among ``elements``.

    Raises:
        DerivationError: A library package has no qualified name.
    """
    names = []
    for element in elements:
        if element["@type"] == "LibraryPackage":
            if not element.get("qualifiedName"):
                raise DerivationError(f"library package {element['@id']} has no qualified name")
            names.append(element["qualifiedName"])
    return names


def mint(element: Element, base: str) -> URIRef:
    """Return the IRI of a project element under the project's ``base``.

    Raises:
        DerivationError: The element has no ``elementId``.
    """
    short_name = element.get("declaredShortName")
    if element["@type"] in REQUIREMENT_METACLASSES and short_name:
        return URIRef(f"{base}requirement/{escape_name(short_name)}")
    if not element.get("elementId"):
        raise DerivationError(f"{element['@type']} {element['@id']} has no elementId")
    return URIRef(f"{base}element/{element['elementId']}")


def mint_all(elements: Sequence[Element], base: str) -> dict[str, URIRef]:
    """Return the IRI of every element, by ``@id``.

    Raises:
        DerivationError: Two elements share an ``@id`` or would share an IRI.
    """
    minted: dict[str, URIRef] = {}
    owners: dict[URIRef, Element] = {}
    for element in elements:
        if element["@id"] in minted:
            raise DerivationError(f"two elements have the @id {element['@id']}")
        iri = mint(element, base)
        if iri in owners:
            first = owners[iri]
            raise DerivationError(
                f"{first.get('qualifiedName') or first['@id']} and "
                f"{element.get('qualifiedName') or element['@id']} would both be minted as {iri}"
            )
        owners[iri] = element
        minted[element["@id"]] = iri
    return minted


def standard_library_iri(identifier: str) -> URIRef:
    """Return the IRI of a standard-library element from its OMG identifier.

    Raises:
        DerivationError: The identifier is not a UUID.
    """
    try:
        return URIRef(STANDARD_LIBRARY + str(uuid.UUID(identifier)))
    except ValueError:
        raise DerivationError(
            f"{identifier!r} is in no project document and is not a UUID, so it is "
            "neither a project element nor a standard-library element"
        ) from None


def literal(metaclass: Metaclass, key: str, value: Any) -> Literal:
    """Return the literal for one scalar JSON value.

    Raises:
        DerivationError: The schema declares ``key`` a reference, or the value is
            not a string, number, or boolean.
    """
    if key in metaclass.references:
        raise DerivationError(
            f"{metaclass.name}.{key} holds a literal, and the schema declares it a "
            f"reference to {metaclass.references[key]}"
        )
    if not isinstance(value, str | int | float | bool):
        raise DerivationError(f"{metaclass.name}.{key} holds {value!r}, which is no JSON scalar")
    return Literal(value)


def emit(
    graph: Graph,
    subject: URIRef,
    metaclass: Metaclass,
    key: str,
    value: Any,
    minted: Mapping[str, URIRef],
) -> None:
    """Add the triples of one JSON property to ``graph``.

    Raises:
        DerivationError: The value holds a reference and the schema declares no
            range for ``key`` in the metaclass, holds a literal where the schema
            declares a reference, or mixes references and literals.
    """
    values = value if isinstance(value, list) else [value]
    references = [is_reference(item) for item in values]
    predicate = TOOLKIT_PROPERTY[key]
    if not any(references):
        for item in values:
            graph.add((subject, predicate, literal(metaclass, key, item)))
        return
    if not all(references):
        raise DerivationError(f"{metaclass.name}.{key} mixes references and literals")
    if key not in metaclass.references:
        raise DerivationError(
            f"{metaclass.name}.{key} holds a reference, and the schema declares no range for it"
        )
    objects: list[Node] = [
        minted.get(item["@id"]) or standard_library_iri(item["@id"]) for item in values
    ]
    if key in ORDERED_PROPERTIES:
        head = BNode()
        Collection(graph, head, objects)
        graph.add((subject, predicate, head))
    else:
        for item in objects:
            graph.add((subject, predicate, item))


def derive(
    elements: Sequence[Element],
    configuration: Configuration,
    metamodel: Metamodel | None = None,
) -> Graph:
    """Derive the normative graph of one project.

    Args:
        elements: The toolkit's full interchange JSON for the project's sources,
            one object per element, with every reference that is not to one of
            these elements resolved into the standard library.
        configuration: The project's configuration. It names the project's base
            and the base of every library package among ``elements``.
        metamodel: The metaclass table; the one shipped in the package by default.

    Returns:
        The graph. Nothing is minted when an error is raised.

    Raises:
        weft.configuration.ConfigurationError: The project's base, or a library
            package's base, is not configured.
        DerivationError: An element's metaclass is not in the schema, a property's
            range cannot be decided from the schema, or two elements would share an IRI.
    """
    base = configuration.project_base()
    for package in library_packages(elements):
        configuration.library_base(package)
    metamodel = metamodel or load_metamodel()
    minted = mint_all(elements, base)
    graph = Graph()
    graph.bind("sysml", "https://www.omg.org/spec/SysML/20250201/")
    graph.bind("tk", TOOLKIT_PROPERTY)
    for element in elements:
        metaclass = metamodel.metaclasses.get(element["@type"])
        if metaclass is None:
            raise DerivationError(f"metaclass {element['@type']} is not in the toolkit's schema")
        subject = minted[element["@id"]]
        graph.add((subject, RDF.type, metaclass.iri))
        for key, value in element.items():
            if key in UNMAPPED_KEYS or value is None or value == []:
                continue
            emit(graph, subject, metaclass, key, value, minted)
    return graph
