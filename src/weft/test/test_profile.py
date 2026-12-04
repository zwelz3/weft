"""The profile package, its trace metadata, and its shapes (docs/SPEC.md R4.1, R4.2, R4.4-R4.6)."""

import uuid

import pytest
from pyshacl import validate
from rdflib import RDF, Graph, Literal, URIRef
from rdflib.namespace import SH

from weft import profile, vocabulary
from weft.configuration import Configuration, ConfigurationError, read_configuration
from weft.normative import DerivationError, derive, resolve_key, trace_links
from weft.test._model import CORPUS, model_sources
from weft.vocabulary import OSLC_RM, PROFILE_PROPERTY

BASE = "https://example.org/test/"
TEST_BASE = "https://example.org/tests/"
VERIFICATION_METHOD = URIRef("urn:uuid:0066c1c7-55af-52b8-8197-37c386a91db1")
SYSML = "https://www.omg.org/spec/SysML/20250201/"
EXTERNAL_NAMESPACES = (
    "http://www.w3.org/",
    "https://www.omg.org/spec/SysML/20250201/",
    "urn:uuid:",
)

BROKEN = """
package Broken {
    private import WeftProfile::*;
    private import VerificationCases::*;
    part def NoShortName { @Component { bearer = material; } }
    part def <'B-1'> NoBearer { @Component; }
    requirement linkedNoShortName;
    requirement <'B-2'> noDocumentationNoMethod;
    requirement <'B-3'> verifiedByCase { doc /* Verified by a case with a method. */ }
    part p;
    satisfy linkedNoShortName by p;
    verification def <'B-4'> Inspection {
        @VerificationMethod { kind = VerificationMethodKind::inspect; }
        objective { verify verifiedByCase; }
    }
}
"""

TRACED = """
package Traced {
    private import WeftProfile::*;
    requirement <'T-1'> traced {
        @TraceLinks { validatedBy = ("test:a.py::one", "test:a.py::two", "test:a.py::three"); }
    }
}
"""


def check(sources, library):
    import sysmlv2

    return [
        f"{finding.unit}:{finding.line}:{finding.col}: {finding.message}"
        for finding in sysmlv2.check(sources, lib=str(library))
    ]


def derive_text(tmp_path, library, text, configuration):
    from weft.toolkit import full_json

    source = tmp_path / "model.sysml"
    source.write_text(text, encoding="utf-8")
    elements = full_json(tmp_path, [source], library, [profile.source()])
    return elements, derive(elements, configuration)


def project_configuration(**key_bases):
    profile_configuration = read_configuration(profile.CONFIGURATION)
    return Configuration(BASE, profile_configuration.library_bases, key_bases)


def shape_validation(graph):
    conforms, report, _ = validate(graph, shacl_graph=profile.shapes(), advanced=True)
    return conforms, report


def results(report):
    rows = set()
    for result in report.subjects(RDF.type, SH.ValidationResult):
        severity = report.value(result, SH.resultSeverity)
        focus = report.value(result, SH.focusNode)
        rows.add((severity, str(focus)))
    return rows


def shape_targets(shapes, shape, graph):
    query = shapes.value(shapes.value(shape, SH.target), SH.select)
    prefixes = {"sysml": SYSML, "tk": vocabulary.TOOLKIT_PROPERTY}
    return {row[0] for row in graph.query(query, initNs=prefixes)}


def identifiers(value):
    values = value if isinstance(value, list) else [value] if value else []
    return [item["@id"] for item in values]


def by_id(elements):
    return {element["@id"]: element for element in elements}


def qualified_name(elements, reference):
    target = by_id(elements).get(reference["@id"]) if reference else None
    return target.get("qualifiedName") if target else None


def metadata_usages(elements, definition):
    return [
        element
        for element in elements
        if element["@type"] == "MetadataUsage"
        and qualified_name(elements, element["metadataDefinition"]) == definition
    ]


def annotated(elements, definition):
    index = by_id(elements)
    return [
        index[target["@id"]]
        for usage in metadata_usages(elements, definition)
        for target in usage["annotatedElement"]
    ]


def feature_value(feature, index):
    for relationship in feature["ownedRelationship"]:
        membership = index[relationship["@id"]]
        if membership["@type"] == "FeatureValue":
            return index[membership["value"]["@id"]]
    return None


def referents(expression, index):
    if expression["@type"] == "FeatureReferenceExpression":
        return [index[expression["referent"]["@id"]]]
    values = []
    for relationship in expression["ownedRelationship"]:
        membership = index[relationship["@id"]]
        if membership["@type"] == "ParameterMembership":
            parameter = index[membership["ownedMemberElement"]["@id"]]
            values.extend(referents(feature_value(parameter, index), index))
    return values


def test_the_profile_passes_the_toolkits_check(library):
    assert check([profile.source()], library) == []


def test_the_corpus_model_passes_the_toolkits_check(library, corpus_configuration):
    sources = [(path.name, path.read_text(encoding="utf-8")) for path in model_sources(CORPUS)]
    assert check([profile.source(), *sources], library) == []


def test_the_profiles_shipped_configuration_names_its_draft_base():
    configuration = read_configuration(profile.CONFIGURATION)
    assert configuration.library_bases == {profile.PACKAGE: vocabulary.PROFILE_BASE}


def test_the_profiles_trace_features_are_the_ones_the_derivation_emits(corpus_elements):
    features = {
        element["declaredName"]
        for element in corpus_elements
        if (element.get("qualifiedName") or "").startswith(f"{profile.TRACE_LINKS}::")
    }
    assert features == set(profile.TRACE_PROPERTIES)


def test_a_test_identifier_links_the_requirement_to_the_tests_iri(library, tmp_path):
    configuration = project_configuration(test=TEST_BASE)
    _, graph = derive_text(tmp_path, library, TRACED, configuration)
    requirement = URIRef(f"{BASE}requirement/T-1")
    tests = set(graph.objects(requirement, OSLC_RM.validatedBy))
    assert tests == {URIRef(f"{TEST_BASE}a%2Epy%3A%3A{name}") for name in ("one", "two", "three")}
    keys = {Literal(f"test:a.py::{name}") for name in ("one", "two", "three")}
    assert keys.isdisjoint(graph.objects(requirement, None))
    for predicate in profile.TRACE_PROPERTIES.values():
        assert not any(isinstance(node, Literal) for node in graph.objects(None, predicate))


def test_the_corpus_emits_every_trace_property_as_an_object_property(corpus_graph):
    for predicate in profile.TRACE_PROPERTIES.values():
        objects = list(corpus_graph.objects(None, predicate))
        assert objects, predicate
        assert all(isinstance(node, URIRef) for node in objects), predicate
    assert (
        URIRef("https://example.org/weft/profile-corpus/requirement/SYS-001"),
        PROFILE_PROPERTY.decidedBy,
        URIRef("https://example.org/weft/decision/0008"),
    ) in corpus_graph


def test_a_key_of_an_unconfigured_kind_names_the_setting(library, tmp_path):
    with pytest.raises(ConfigurationError, match=r'key-kind\."test"\.base is not set'):
        derive_text(tmp_path, library, TRACED, project_configuration())


@pytest.mark.parametrize("key", ["no-kind", ":empty-kind", "empty-identifier:"])
def test_a_key_not_of_the_form_kind_identifier_fails(key):
    with pytest.raises(DerivationError, match="not of the form kind:identifier"):
        resolve_key(key, Configuration(key_bases={"no-kind": TEST_BASE}), "here")


def test_a_trace_feature_the_profile_does_not_define_fails():
    def element(metaclass, **properties):
        identifier = str(uuid.uuid4())
        return {"@id": identifier, "@type": metaclass, "elementId": identifier, **properties}

    definition = element("MetadataDefinition", qualifiedName=profile.TRACE_LINKS)
    feature = element("ReferenceUsage", name="satisfiedBy", ownedRelationship=[])
    usage = element(
        "MetadataUsage",
        metadataDefinition={"@id": definition["@id"]},
        annotatedElement=[],
        ownedFeature=[{"@id": feature["@id"]}],
    )
    with pytest.raises(DerivationError, match=r"TraceLinks\.satisfiedBy .* is not a feature"):
        trace_links([definition, feature, usage], {}, Configuration())


def test_the_corpus_uses_every_stereotype_and_trace_property(corpus_elements):
    definitions = {
        element["qualifiedName"]
        for element in corpus_elements
        if element["@type"] == "MetadataDefinition"
        and element["qualifiedName"].startswith(f"{profile.PACKAGE}::")
    }
    unused = {
        definition for definition in definitions if not annotated(corpus_elements, definition)
    }
    assert definitions and not unused
    index = by_id(corpus_elements)
    used = {
        index[feature["@id"]]["name"]
        for usage in metadata_usages(corpus_elements, profile.TRACE_LINKS)
        for feature in usage["ownedFeature"]
    }
    assert used == set(profile.TRACE_PROPERTIES)


def test_the_corpus_uses_each_kind_of_bearer_value(corpus_elements):
    index = by_id(corpus_elements)
    lists = []
    for usage in metadata_usages(corpus_elements, f"{profile.PACKAGE}::Component"):
        for owned in usage["ownedFeature"]:
            lists.append(
                [
                    value.get("qualifiedName")
                    for value in referents(feature_value(index[owned["@id"]], index), index)
                ]
            )
    values = {value for bearers in lists for value in bearers}
    assert {"WeftProfile::material", "WeftProfile::information"} <= values
    assert any(not value.startswith("WeftProfile::") for value in values)
    assert any(len(bearers) > 1 for bearers in lists)


def test_the_corpus_has_an_interface_element_of_each_row_of_decision_0006(corpus_elements):
    rows = {
        (element["@type"].endswith("Definition"), bool(element.get("isIndividual")))
        for element in annotated(corpus_elements, f"{profile.PACKAGE}::Interface")
    }
    assert rows == {(True, False), (False, False), (True, True), (False, True)}


def test_the_corpus_has_the_requirements_decision_0008_lists(corpus_elements):
    index = by_id(corpus_elements)
    linked = {
        "satisfy": {
            identifier
            for element in corpus_elements
            for identifier in identifiers(element.get("satisfiedRequirement"))
        },
        "verify": {
            identifier
            for element in corpus_elements
            for identifier in identifiers(element.get("verifiedRequirement"))
        },
        "derivation": {
            feature["@id"]
            for element in corpus_elements
            if element["@type"] == "ConnectionUsage"
            for feature in element["relatedFeature"]
        },
        "dependency": {
            target["@id"]
            for element in corpus_elements
            if element["@type"] == "Dependency"
            for target in element["client"] + element["supplier"]
        },
        "trace metadata": {
            element["@id"] for element in annotated(corpus_elements, profile.TRACE_LINKS)
        },
    }
    for kind, linked_ids in linked.items():
        assert any(
            index[identifier]["@type"] == "RequirementUsage"
            and index[identifier].get("declaredShortName")
            for identifier in linked_ids
        ), kind
    assert any(element["@type"] == "RequirementDefinition" for element in corpus_elements)
    assert any(
        element["@type"] == "RequirementUsage"
        and not element.get("declaredShortName")
        and index[element["owningNamespace"]["@id"]]["@type"] == "RequirementUsage"
        for element in corpus_elements
    )


def test_every_shape_states_a_severity():
    shapes = profile.shapes()
    declared = set(shapes.subjects(RDF.type, SH.NodeShape)) | set(shapes.subjects(SH.path, None))
    declared |= set(shapes.objects(None, SH.qualifiedValueShape))
    assert declared
    assert [shape for shape in declared if shapes.value(shape, SH.severity) is None] == []


def test_every_violation_shape_targets_the_corpus_and_the_corpus_conforms(corpus_graph):
    shapes = profile.shapes()
    violation_shapes = [
        shape
        for shape in shapes.subjects(RDF.type, SH.NodeShape)
        if any(
            shapes.value(property_shape, SH.severity) == SH.Violation
            for property_shape in shapes.objects(shape, SH.property)
        )
    ]
    assert violation_shapes
    for shape in violation_shapes:
        assert shape_targets(shapes, shape, corpus_graph), shape
    conforms, report = shape_validation(corpus_graph)
    assert conforms, results(report)
    assert results(report) == set()


def test_the_shapes_report_each_broken_rule(library, tmp_path):
    elements, graph = derive_text(tmp_path, library, BROKEN, project_configuration())
    index = {element.get("qualifiedName"): element for element in elements}

    def iri(name):
        return f"{BASE}element/{index[name]['elementId']}"

    component_usage = next(
        usage
        for usage in metadata_usages(elements, f"{profile.PACKAGE}::Component")
        if usage["annotatedElement"][0]["@id"] == index["Broken::NoBearer"]["@id"]
    )
    conforms, report = shape_validation(graph)
    assert not conforms
    assert results(report) == {
        (SH.Violation, iri("Broken::NoShortName")),
        (SH.Violation, f"{BASE}element/{component_usage['elementId']}"),
        (SH.Violation, iri("Broken::linkedNoShortName")),
        (SH.Warning, f"{BASE}requirement/B-2"),
    }


def test_a_requirement_without_a_verification_method_is_named(library, tmp_path):
    _, graph = derive_text(tmp_path, library, BROKEN, project_configuration())
    _, report = shape_validation(graph)
    messages = {
        (str(report.value(result, SH.focusNode)), str(report.value(result, SH.resultMessage)))
        for result in report.subjects(RDF.type, SH.ValidationResult)
    }
    assert (
        f"{BASE}requirement/B-2",
        "A requirement with a declared short name has no verification method.",
    ) in messages
    assert not any(focus == f"{BASE}requirement/B-3" for focus, _ in messages)


def test_the_shapes_take_weft_namespaces_from_the_one_definition():
    text = profile.SHAPES.read_text(encoding="utf-8")
    shapes = Graph().parse(data=text, format="turtle")
    assert dict(shapes.namespaces())["tk"] == URIRef(str(vocabulary.TOOLKIT_PROPERTY))
    assert dict(shapes.namespaces())["wsh"] == URIRef(str(vocabulary.SHAPES))
    iris = {node for triple in shapes for node in triple if isinstance(node, URIRef)}
    foreign = {
        iri for iri in iris if not str(iri).startswith((vocabulary.NAMESPACE, *EXTERNAL_NAMESPACES))
    }
    assert foreign == set()
    assert VERIFICATION_METHOD in iris


def test_the_verification_method_iri_is_the_standard_librarys(corpus_graph):
    assert (
        None,
        vocabulary.TOOLKIT_PROPERTY.metadataDefinition,
        VERIFICATION_METHOD,
    ) in corpus_graph
