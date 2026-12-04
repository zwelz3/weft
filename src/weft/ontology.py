"""Export the classes and properties of a library package as OWL (OQ4, decision 0009).

A named definition the package owns, directly or through nested namespaces
other than a nested library package, becomes an ``owl:Class``. A
subclassification between two exported classes becomes ``rdfs:subClassOf``. A
part, port, interface, reference, or attribute usage that an exported class
owns, and whose first type is an exported class, becomes an
``owl:ObjectProperty`` with the owner as domain and the type as range.
Every IRI is minted under the package's configured base.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from rdflib import OWL, RDF, RDFS, Graph, URIRef

from weft.configuration import Configuration
from weft.normative import DerivationError, Element, escape_name

FEATURE_METACLASSES = frozenset(
    {"PartUsage", "PortUsage", "InterfaceUsage", "ReferenceUsage", "AttributeUsage"}
)


def reference(element: Element, key: str) -> str | None:
    """Return the ``@id`` a single-valued reference property holds, or ``None``."""
    value = element.get(key)
    return value["@id"] if isinstance(value, dict) else None


def owned_by(element: Element, package_id: str, by_id: Mapping[str, Element]) -> bool:
    """Return whether ``element`` is in the library package ``package_id``.

    An element is in the package at any depth of nesting, except inside a nested
    library package, which exports its own elements.
    """
    owner = reference(element, "owningNamespace")
    while owner is not None:
        if owner == package_id:
            return True
        namespace = by_id.get(owner)
        if namespace is None or namespace["@type"] == "LibraryPackage":
            return False
        owner = reference(namespace, "owningNamespace")
    return False


def find_package(elements: Sequence[Element], package: str) -> Element:
    """Return the library package with qualified name ``package``.

    Raises:
        DerivationError: No library package has that qualified name.
    """
    for element in elements:
        if element["@type"] == "LibraryPackage" and element.get("qualifiedName") == package:
            return element
    raise DerivationError(f"no library package is named {package}")


def export_library_package(
    elements: Sequence[Element], package: str, configuration: Configuration
) -> Graph:
    """Export the classes and object properties of one library package.

    Args:
        elements: The toolkit's full interchange JSON holding the package.
        package: The package's qualified name.
        configuration: A configuration naming the package's base.

    Returns:
        The OWL graph, every class and property minted under the package's base.

    Raises:
        weft.configuration.ConfigurationError: The package's base is not configured.
        DerivationError: No library package has that name, or two exported
            classes share a declared name.
    """
    base = configuration.library_base(package)
    package_id = find_package(elements, package)["@id"]
    by_id = {element["@id"]: element for element in elements}
    graph = Graph()
    classes: dict[str, URIRef] = {}
    names: dict[URIRef, str] = {}
    for element in elements:
        name = element.get("declaredName")
        if not (
            element["@type"].endswith("Definition")
            and name
            and owned_by(element, package_id, by_id)
        ):
            continue
        iri = URIRef(f"{base}class/{escape_name(name)}")
        qualified_name = element.get("qualifiedName") or name
        if iri in names:
            raise DerivationError(f"{names[iri]} and {qualified_name} are both {iri}")
        names[iri] = qualified_name
        classes[element["@id"]] = iri
        graph.add((iri, RDF.type, OWL.Class))

    for element in elements:
        if element["@type"] == "Subclassification":
            general = classes.get(reference(element, "superclassifier") or "")
            specific = classes.get(reference(element, "subclassifier") or "")
            if general and specific:
                graph.add((specific, RDFS.subClassOf, general))
        elif element["@type"] == "FeatureMembership":
            owner = reference(element, "owningType")
            member = by_id.get(reference(element, "ownedMemberElement") or "")
            name = element.get("memberName")
            if owner not in classes or member is None or not name:
                continue
            if member["@type"] not in FEATURE_METACLASSES or not member.get("type"):
                continue
            target = classes.get(member["type"][0]["@id"])
            if target is None:
                continue
            owner_name = by_id[owner]["declaredName"]
            iri = URIRef(f"{base}property/{escape_name(owner_name)}/{escape_name(name)}")
            graph.add((iri, RDF.type, OWL.ObjectProperty))
            graph.add((iri, RDFS.domain, classes[owner]))
            graph.add((iri, RDFS.range, target))
    return graph
