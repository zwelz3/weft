"""Library package export and library package bases (docs/SPEC.md R2.6)."""

import dataclasses

import pytest
from rdflib import OWL, RDF, RDFS, URIRef

from weft.configuration import ConfigurationError
from weft.normative import derive
from weft.ontology import export_library_package

VOCABULARIES = (str(RDF), str(RDFS), str(OWL))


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


def test_a_library_package_with_no_base_fails_naming_the_setting(model_elements, configuration):
    libraries = {"StandInProfile": configuration.library_base("StandInProfile")}
    missing = dataclasses.replace(configuration, library_bases=libraries)
    setting = r'library-package\."PumpLibrary"\.base is not set'
    with pytest.raises(ConfigurationError, match=setting):
        derive(model_elements, missing)
    with pytest.raises(ConfigurationError, match=setting):
        export_library_package(model_elements, "PumpLibrary", missing)
