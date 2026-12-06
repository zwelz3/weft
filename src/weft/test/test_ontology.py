"""Library package export and library package bases (docs/SPEC.md R2.6)."""

import dataclasses
import uuid

import pytest
from rdflib import OWL, RDF, RDFS, URIRef

from weft.configuration import Configuration, ConfigurationError
from weft.normative import derive
from weft.ontology import export_library_package

VOCABULARIES = (str(RDF), str(RDFS), str(OWL))
OUTER = "https://example.org/outer/"
INNER = "https://example.org/inner/"
CCSDS_CLASSES = (
    "TcDeframer",
    "SpacePacketDeframer",
    "TmFramer",
    "SpacePacketFramer",
    "ApidManager",
)


def element(metaclass, owner=None, **properties):
    identifier = str(uuid.uuid4())
    if owner is not None:
        properties["owningNamespace"] = {"@id": owner["@id"]}
    return {"@id": identifier, "@type": metaclass, "elementId": identifier, **properties}


def nested_libraries():
    outer = element("LibraryPackage", qualifiedName="Outer")
    inner = element("LibraryPackage", outer, qualifiedName="Outer::Inner")
    plain = element("Package", outer, qualifiedName="Outer::Plain")
    return [
        outer,
        inner,
        plain,
        element("PartDefinition", outer, declaredName="Direct"),
        element("PartDefinition", plain, declaredName="InPlainPackage"),
        element("PartDefinition", inner, declaredName="Direct"),
        element("PartDefinition", inner, declaredName="InInnerLibrary"),
    ]


def test_every_exported_iri_starts_with_the_library_packages_base(model_elements, configuration):
    base = configuration.library_base("PumpLibrary")
    graph = export_library_package(model_elements, "PumpLibrary", configuration)
    terms = {
        node
        for triple in graph
        for node in triple
        if isinstance(node, URIRef) and not str(node).startswith(VOCABULARIES)
    }
    assert URIRef(f"{base}class/PumpSystem") in terms
    assert URIRef(f"{base}property/PumpSystem/pump") in terms
    assert all(str(term).startswith(base) for term in terms)
    assert URIRef(f"{base}class/Component") not in terms


def test_the_fprime_models_nested_library_package_mints_its_classes_under_its_own_base(
    fprime_elements, fprime_configuration
):
    ccsds = fprime_configuration.library_base("Svc::Ccsds")
    svc = fprime_configuration.library_base("Svc")
    graph = export_library_package(fprime_elements, "Svc::Ccsds", fprime_configuration)
    assert set(graph.subjects(RDF.type, OWL.Class)) == {
        URIRef(f"{ccsds}class/{name}") for name in CCSDS_CLASSES
    }
    terms = {
        node
        for triple in graph
        for node in triple
        if isinstance(node, URIRef) and not str(node).startswith(VOCABULARIES)
    }
    assert all(str(term).startswith(ccsds) for term in terms)
    assert not any(str(term).startswith(svc) for term in terms)
    svc_classes = export_library_package(fprime_elements, "Svc", fprime_configuration)
    assert {URIRef(f"{svc}class/{name}") for name in CCSDS_CLASSES}.isdisjoint(
        svc_classes.subjects(RDF.type, OWL.Class)
    )


def test_a_library_package_with_no_base_fails_naming_the_setting(model_elements, configuration):
    libraries = {"StandInProfile": configuration.library_base("StandInProfile")}
    missing = dataclasses.replace(configuration, library_bases=libraries)
    setting = r'library-package\."PumpLibrary"\.base is not set'
    with pytest.raises(ConfigurationError, match=setting):
        derive(model_elements, missing)
    with pytest.raises(ConfigurationError, match=setting):
        export_library_package(model_elements, "PumpLibrary", missing)


def test_a_nested_library_package_exports_its_own_classes():
    elements = nested_libraries()
    configuration = Configuration(None, {"Outer": OUTER, "Outer::Inner": INNER})
    outer = export_library_package(elements, "Outer", configuration)
    inner = export_library_package(elements, "Outer::Inner", configuration)
    assert set(outer.subjects(RDF.type, OWL.Class)) == {
        URIRef(f"{OUTER}class/Direct"),
        URIRef(f"{OUTER}class/InPlainPackage"),
    }
    assert set(inner.subjects(RDF.type, OWL.Class)) == {
        URIRef(f"{INNER}class/Direct"),
        URIRef(f"{INNER}class/InInnerLibrary"),
    }


def test_a_subclassification_between_exported_classes_is_subclass_of():
    package = element("LibraryPackage", qualifiedName="Outer")
    general = element("PartDefinition", package, declaredName="General")
    specific = element("PartDefinition", package, declaredName="Specific")
    subclassification = element(
        "Subclassification",
        superclassifier={"@id": general["@id"]},
        subclassifier={"@id": specific["@id"]},
    )
    graph = export_library_package(
        [package, general, specific, subclassification],
        "Outer",
        Configuration(None, {"Outer": OUTER}),
    )
    assert (
        URIRef(f"{OUTER}class/Specific"),
        RDFS.subClassOf,
        URIRef(f"{OUTER}class/General"),
    ) in graph
