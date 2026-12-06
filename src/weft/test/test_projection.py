"""The projection and its draft vocabulary (docs/SPEC.md R3.1 to R3.3)."""

import re
from pathlib import Path

import pytest
from rdflib import OWL, RDF, Graph, Literal, URIRef
from rdflib.namespace import Namespace

from weft import profile, projection, vocabulary
from weft.configuration import Configuration
from weft.normative import derive, element_iris, standard_library_iri
from weft.projection import ClaimVerdict
from weft.test._checkout import ROOT, needs_checkout
from weft.vocabulary import PROJECTION, TOOLKIT_PROPERTY

SYSML = Namespace("https://www.omg.org/spec/SysML/20250201/")
VOCABULARY_STATUS = URIRef("http://www.w3.org/2003/06/sw-vocab-status/ns#term_status")
VERDICTS = {"satisfied", "violated", "undecided"}
VERIFICATION_CASES = {"VerificationCaseUsage", "VerificationCaseDefinition"}
WEFT_NAMESPACES = (
    str(vocabulary.TOOLKIT_PROPERTY),
    str(vocabulary.PROFILE_PROPERTY),
    str(vocabulary.PROJECTION),
    str(vocabulary.SHAPES),
    vocabulary.PROFILE_BASE,
)
IRI = re.compile(r"""https?://[^\s<>"']+""")
THREAD_QUERIES = ROOT / "queries"
THREAD_QUERY_ROWS = {
    "pump-system": {
        "orphan-components.rq": 3,
        "requirement-satisfied-by.rq": 6,
        "requirement-verified-by.rq": 2,
        "unsatisfied-requirements.rq": 0,
        "unverified-requirements.rq": 4,
    },
    "fprime-comccsds": {
        "orphan-components.rq": 6,
        "requirement-satisfied-by.rq": 23,
        "requirement-verified-by.rq": 0,
        "unsatisfied-requirements.rq": 0,
        "unverified-requirements.rq": 20,
    },
    "profile-corpus": {
        "orphan-components.rq": 1,
        "requirement-satisfied-by.rq": 2,
        "requirement-verified-by.rq": 5,
        "unsatisfied-requirements.rq": 4,
        "unverified-requirements.rq": 0,
    },
}

NEGATED = """
package Negated {
    part def Box { attribute width; }
    requirement def Narrow {
        subject box : Box;
        require constraint { box.width <= 10 }
    }
    requirement <'N-1'> narrow : Narrow;
    part wide : Box { attribute :>> width = 12; }
    not satisfy narrow by wide;
}
"""


def by_id(elements):
    return {element["@id"]: element for element in elements}


def identifiers(value):
    values = value if isinstance(value, list) else [value] if value else []
    return [item["@id"] for item in values]


def iri_of(iris, identifier):
    return iris.get(identifier) or standard_library_iri(identifier)


def short_named(element, metaclass):
    return element["@type"] == metaclass and bool(element.get("declaredShortName"))


def expected_components(elements, iris):
    index = by_id(elements)
    stereotyped = {
        annotated
        for usage in elements
        if usage["@type"] == "MetadataUsage"
        and index.get(usage["metadataDefinition"]["@id"], {}).get("declaredName") == "Component"
        for annotated in identifiers(usage["annotatedElement"])
    }
    return {
        iris[element["@id"]]
        for element in elements
        if short_named(element, "PartUsage")
        and {element["@id"], *identifiers(element.get("type"))} & stereotyped
    }


def expected_claims(elements, iris):
    return {
        (
            iris[element["@id"]],
            iri_of(iris, element["satisfiedRequirement"]["@id"]),
            iri_of(iris, element["satisfyingFeature"]["@id"]),
        )
        for element in elements
        if element["@type"] == "SatisfyRequirementUsage" and not element.get("isNegated")
    }


def expected_verifications(elements, iris):
    index = by_id(elements)
    links = set()
    for membership in elements:
        if membership["@type"] != "RequirementVerificationMembership":
            continue
        requirement = index[membership["verifiedRequirement"]["@id"]]
        case = index[index[membership["owningType"]["@id"]]["owner"]["@id"]]
        if short_named(requirement, "RequirementUsage") and case["@type"] in VERIFICATION_CASES:
            links.add((iris[requirement["@id"]], iris[case["@id"]]))
    return links


def projected(graph, predicate):
    return set(graph.subject_objects(predicate))


def test_every_requirement_component_claim_and_verification_appears(projected_model):
    elements, derived, configuration = projected_model
    graph = derived.graph
    iris = element_iris(elements, configuration)
    requirements = {
        iris[element["@id"]] for element in elements if short_named(element, "RequirementUsage")
    }
    assert requirements
    assert set(graph.subjects(RDF.type, PROJECTION.Requirement)) == requirements
    components = expected_components(elements, iris)
    assert components
    assert set(graph.subjects(RDF.type, PROJECTION.Component)) == components
    claims = expected_claims(elements, iris)
    assert claims
    assert set(graph.subjects(RDF.type, PROJECTION.SatisfyClaim)) == {
        claim for claim, _, _ in claims
    }
    assert {
        (claim, requirement, feature)
        for claim, requirement in projected(graph, PROJECTION.requirement)
        for feature in graph.objects(claim, PROJECTION.satisfiedBy)
    } == claims
    assert projected(graph, PROJECTION.verifiedBy) == expected_verifications(elements, iris)


def test_each_requirement_and_component_carries_its_short_name(projected_model):
    elements, derived, configuration = projected_model
    iris = element_iris(elements, configuration)
    typed = {
        node
        for kind in (PROJECTION.Requirement, PROJECTION.Component)
        for node in derived.graph.subjects(RDF.type, kind)
    }
    assert typed
    for element in elements:
        if iris[element["@id"]] in typed:
            assert set(derived.graph.objects(iris[element["@id"]], PROJECTION.shortName)) == {
                Literal(element["declaredShortName"])
            }


def test_each_claim_carries_the_verdict_verify_gives_it(projected_model):
    elements, derived, configuration = projected_model
    iris = element_iris(elements, configuration)
    claims = set(derived.graph.subjects(RDF.type, PROJECTION.SatisfyClaim))
    verdicts = {claim: set(derived.graph.objects(claim, PROJECTION.verdict)) for claim in claims}
    assert all(len(found) == 1 for found in verdicts.values())
    assert {str(found.pop()) for found in verdicts.values()} <= VERDICTS
    assert derived.unattached == []
    assert {claim for claim, _, _ in expected_claims(elements, iris)} == claims


def test_the_corpus_claims_carry_a_satisfied_and_a_violated_verdict(
    corpus_export, corpus_projection, corpus_configuration
):
    iris = element_iris(corpus_export.elements, corpus_configuration)
    by_feature = {
        element["satisfyingFeature"]["@id"]: iris[element["@id"]]
        for element in corpus_export.elements
        if element["@type"] == "SatisfyRequirementUsage"
    }
    features = {
        element["qualifiedName"]: element["@id"]
        for element in corpus_export.elements
        if element["@type"] == "PartUsage" and element.get("qualifiedName")
    }
    verdict = {
        name: corpus_projection.graph.value(
            by_feature[features[f"PlantRequirements::{name}"]], PROJECTION.verdict
        )
        for name in ("pump1", "pump2")
    }
    assert verdict == {"pump1": Literal("satisfied"), "pump2": Literal("violated")}
    assert {verdict.verdict for verdict in corpus_export.verdicts} == {"satisfied", "violated"}


def test_a_verdict_for_no_claim_or_sharing_a_claim_is_attached_to_none_and_reported():
    claims = [URIRef(f"https://example.org/test/element/{name}") for name in ("one", "two")]
    requirement = URIRef("https://example.org/test/requirement/R-1")
    feature = URIRef("https://example.org/test/element/part")
    normative = Graph()
    for claim in claims:
        normative.add((claim, RDF.type, SYSML.SatisfyRequirementUsage))
        normative.add((claim, TOOLKIT_PROPERTY.satisfiedRequirement, requirement))
        normative.add((claim, TOOLKIT_PROPERTY.satisfyingFeature, feature))
    iris = {"one": claims[0], "two": claims[1], "part": feature}
    verdicts = [
        ClaimVerdict("one", "satisfied"),
        ClaimVerdict("two", "violated"),
        ClaimVerdict("two", "satisfied"),
        ClaimVerdict("part", "undecided"),
        ClaimVerdict("unknown", "violated"),
    ]
    derived = projection.project(normative, verdicts, iris)
    assert set(derived.graph.subject_objects(PROJECTION.verdict)) == {
        (claims[0], Literal("satisfied"))
    }
    assert sorted(derived.unattached) == sorted(verdicts[1:])


def test_a_negated_claim_is_no_satisfy_claim_and_its_verdict_is_reported(library, tmp_path):
    from weft.toolkit import export

    source = tmp_path / "model.sysml"
    source.write_text(NEGATED, encoding="utf-8")
    exported = export(tmp_path, [source], library)
    configuration = Configuration("https://example.org/test/")
    derived = projection.project(
        derive(exported.elements, configuration),
        exported.verdicts,
        element_iris(exported.elements, configuration),
    )
    assert exported.verdicts and all(
        verdict.verdict == "satisfied" for verdict in exported.verdicts
    )
    assert set(derived.graph.subjects(RDF.type, PROJECTION.SatisfyClaim)) == set()
    assert derived.unattached == exported.verdicts


def test_a_requirement_verified_in_an_objective_is_verified_by_the_case(
    model_projection, corpus_projection
):
    pump = "https://example.org/pump-system/requirement/"
    cases = {
        str(case)
        for requirement in ("REQ-001", "REQ-002")
        for case in model_projection.graph.objects(
            URIRef(pump + requirement), PROJECTION.verifiedBy
        )
    }
    assert len(cases) == 1
    corpus = corpus_projection.graph
    linked = {
        (
            str(corpus.value(requirement, PROJECTION.shortName)),
            str(corpus.value(case, PROJECTION.shortName)),
        )
        for requirement, case in corpus.subject_objects(PROJECTION.verifiedBy)
    }
    assert linked == {
        ("SYS-001", "VER-002"),
        ("SYS-002", "VER-002"),
        ("SYS-003", "VER-003"),
        ("SYS-004", "VER-003"),
        ("SYS-005", "VER-001"),
    }


def test_every_verification_case_is_typed(projected_model):
    _, derived, _ = projected_model
    cases = {case for _, case in derived.graph.subject_objects(PROJECTION.verifiedBy)}
    assert set(derived.graph.subjects(RDF.type, PROJECTION.VerificationCase)) == cases


def test_the_projection_emits_object_properties_as_iris_and_datatype_properties_as_literals(
    projected_model,
):
    _, derived, _ = projected_model
    terms = projection.vocabulary()
    for predicate in terms.subjects(RDF.type, OWL.ObjectProperty):
        assert all(isinstance(node, URIRef) for node in derived.graph.objects(None, predicate))
    for predicate in terms.subjects(RDF.type, OWL.DatatypeProperty):
        assert all(isinstance(node, Literal) for node in derived.graph.objects(None, predicate))


def test_the_projection_uses_only_the_vocabularys_terms(projected_model):
    _, derived, _ = projected_model
    terms = set(projection.vocabulary().subjects(VOCABULARY_STATUS, None))
    used = set(derived.graph.predicates()) | set(derived.graph.objects(None, RDF.type))
    assert used - {RDF.type} <= terms


def test_the_models_use_every_projection_term(
    model_projection, fprime_projection, corpus_projection
):
    graph = model_projection.graph + fprime_projection.graph + corpus_projection.graph
    terms = projection.vocabulary()
    for term in terms.subjects(RDF.type, OWL.Class):
        assert (None, RDF.type, term) in graph, term
    for kind in (OWL.ObjectProperty, OWL.DatatypeProperty):
        for term in terms.subjects(RDF.type, kind):
            assert (None, term, None) in graph, term
    assert {str(verdict) for verdict in graph.objects(None, PROJECTION.verdict)} == VERDICTS


def construct_template(path):
    text = path.read_text(encoding="utf-8")
    return text.split("CONSTRUCT", 1)[1].split("WHERE", 1)[0]


def test_each_projection_term_but_the_short_name_is_constructed_by_one_query():
    templates = {path.name: construct_template(path) for path in projection.construct_queries()}
    assert len(templates) == 4
    terms = projection.vocabulary()
    for term in terms.subjects(VOCABULARY_STATUS, None):
        name = str(term).removeprefix(str(PROJECTION))
        if not name or term in (PROJECTION.shortName, PROJECTION.verdict):
            continue
        constructing = [
            file for file, template in templates.items() if re.search(rf"proj:{name}\b", template)
        ]
        assert len(constructing) == 1, (term, constructing)
    assert not any("proj:verdict" in template for template in templates.values())


def shipped_vocabularies():
    return sorted((Path(projection.__file__).parent / "vocabularies").glob("*.ttl"))


def test_every_term_of_a_shipped_vocabulary_is_labeled_draft():
    assert shipped_vocabularies()
    for path in shipped_vocabularies():
        graph = Graph().parse(path, format="turtle")
        terms = {
            node
            for node in set(graph.subjects()) | set(graph.objects(None, RDF.type))
            if isinstance(node, URIRef) and str(node).startswith(vocabulary.NAMESPACE)
        }
        assert terms
        for term in terms:
            assert (term, VOCABULARY_STATUS, Literal("draft")) in graph, term


def weft_iris_outside_the_definition(paths):
    return {
        (path.name, iri)
        for path in paths
        for iri in IRI.findall(path.read_text(encoding="utf-8"))
        if "weft" in iri.lower() and not iri.startswith(WEFT_NAMESPACES)
    }


def test_the_shipped_vocabulary_shape_and_query_files_take_weft_namespaces_from_one_definition():
    package = Path(projection.__file__).parent
    paths = [
        *shipped_vocabularies(),
        profile.SHAPES,
        *projection.construct_queries(),
    ]
    assert weft_iris_outside_the_definition(paths) == set()
    assert dict(projection.vocabulary().namespaces())["proj"] == URIRef(str(PROJECTION))
    assert all(path.is_relative_to(package) for path in paths)


@needs_checkout
def test_the_thread_queries_take_weft_namespaces_from_one_definition():
    paths = sorted(THREAD_QUERIES.glob("*.rq"))
    assert len(paths) == 5
    assert weft_iris_outside_the_definition(paths) == set()
    for path in paths:
        assert f"PREFIX proj: <{PROJECTION}>" in path.read_text(encoding="utf-8")


@needs_checkout
@pytest.mark.parametrize("model", sorted(THREAD_QUERY_ROWS))
def test_the_thread_queries_answer_on_each_models_projection(request, model):
    fixture = {
        "pump-system": "model_projection",
        "fprime-comccsds": "fprime_projection",
        "profile-corpus": "corpus_projection",
    }[model]
    graph = request.getfixturevalue(fixture).graph
    rows = {
        path.name: len(list(graph.query(path.read_text(encoding="utf-8"))))
        for path in sorted(THREAD_QUERIES.glob("*.rq"))
    }
    assert rows == THREAD_QUERY_ROWS[model]
