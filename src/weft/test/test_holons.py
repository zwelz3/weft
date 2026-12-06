"""Version holons, source holons, and the model holon (docs/SPEC.md R6.1 to R6.6)."""

import shutil
import subprocess
import time
from pathlib import Path

import pytest
from holonic import SealedPortalError
from pyshacl import validate
from rdflib import OWL, RDF, RDFS, Graph, Literal, Namespace, URIRef

from weft import holons
from weft.adapters import read_dictionary, read_test_inventory, read_test_results
from weft.configuration import (
    CONFIGURATION_FILE,
    Configuration,
    RecordedRef,
    read_configuration,
)
from weft.holons import Intent, Version, build_holons, model_holon, source_holon, version_holon
from weft.projection import Projection
from weft.refs import RefError, sources_at
from weft.test._checkout import ROOT, needs_checkout
from weft.test._model import FPRIME
from weft.vocabulary import DICTIONARY, MODEL, TEST, TOOLKIT_PROPERTY

CGA = Namespace("urn:holonic:ontology:")
SH = Namespace("http://www.w3.org/ns/shacl#")
BOOLEAN = URIRef("http://www.w3.org/2001/XMLSchema#boolean")
STRING = URIRef("http://www.w3.org/2001/XMLSchema#string")
WSH = Namespace("https://example.org/weft/shapes#")
MODEL_VOCABULARY = Path(holons.__file__).with_name("vocabularies") / "model.ttl"

FPRIME_BASE_COMMIT = "659059a23f926084db5d826b4342a9e156df8cd4"
FPRIME_CAPTURE_COMMIT = "59fe8e9fca405015b652983a3805d70608f6a534"
FPRIME_PATTERNS = ("models/fprime-comccsds/*.sysml", "spike/model/profile.sysml")
FPRIME_REPOSITORY = "https://github.com/zwelz3/weft"
FPRIME_HOLONS_SECONDS = 30
DATA = ROOT / "data" / "fprime-comccsds"
RESULTS_COMMIT = "fa2fe5654e386171111cc659cefaa13afd4e9e09"
DROP_COUNT_CHANNELS = {
    "ComCcsds.comQueue.comIngressDropped",
    "ComCcsds.comQueue.buffIngressDropped",
    "ComCcsds.comQueue.comManagedDropped",
    "ComCcsds.comQueue.buffManagedDropped",
}
TAGGED_TESTS = {
    "OffNominal.ComPacketAsyncIngressDrop",
    "OffNominal.BufferAsyncIngressDrop",
    "OffNominal.ConcurrentComAsyncIngressDrop",
    "OffNominal.FifoDropNewestAccounting",
    "OffNominal.FifoDropOldestAccounting",
}

BASE = "https://example.org/pump/"
REPOSITORY = "https://example.org/pump.git"
SHAPES = "https://example.org/pump/intent/{}/shapes"
FIRST_MODEL = """package Pump {
    requirement <'P-1'> delivery {
        doc /* The pump delivers a flow of at least 2 l/s. */
    }
}
"""
SECOND_MODEL = """package Pump {
    private import VerificationCases::*;
    requirement <'P-1'> delivery {
        doc /* The pump delivers a flow of at least 2 l/s. */
        @VerificationMethod { kind = VerificationMethodKind::test; }
    }
}
"""
GIT_IDENTITY = (
    "-c",
    "user.name=Weft tests",
    "-c",
    "user.email=tests@example.org",
    "-c",
    "commit.gpgsign=false",
    "-c",
    "tag.gpgsign=false",
)


def git(directory, *arguments):
    completed = subprocess.run(
        ["git", "-C", str(directory), *GIT_IDENTITY, *arguments],
        capture_output=True,
        check=True,
    )
    return completed.stdout.decode("utf-8").strip()


def commit(directory, text, message, name="pump.sysml"):
    (directory / name).write_bytes(text.encode("utf-8"))
    git(directory, "add", name)
    git(directory, "commit", "-q", "-m", message)
    return git(directory, "rev-parse", "HEAD")


@pytest.fixture
def repository(tmp_path):
    """A repository whose tag ``v1`` and branch ``main`` hold two versions of a pump model."""
    if shutil.which("git") is None:
        pytest.skip("git is not on the path")
    directory = tmp_path / "pump"
    directory.mkdir()
    git(directory, "init", "-q")
    git(directory, "symbolic-ref", "HEAD", "refs/heads/main")
    first = commit(directory, FIRST_MODEL, "Add P-1")
    git(directory, "tag", "v1")
    second = commit(directory, SECOND_MODEL, "Give P-1 a verification method")
    return directory, first, second


def pump_configuration(directory, tag_commit):
    path = directory.parent / CONFIGURATION_FILE
    path.write_text(
        f'[project]\nbase = "{BASE}"\nrepository = "{REPOSITORY}"\n\n'
        f'[branch.main]\ncurrent = true\n\n[tag.v1]\ncommit = "{tag_commit}"\n',
        encoding="utf-8",
    )
    return read_configuration(path)


def synthetic_version(kind, name, commit_hash, current=False):
    commit_hash = commit_hash * 40
    normative = Graph()
    normative.add((URIRef(f"{BASE}element/{name}"), RDF.type, URIRef(f"{BASE}Thing")))
    return Version(
        RecordedRef(kind, name, commit_hash if kind == "tag" else None, current),
        commit_hash,
        normative,
        Projection(Graph(), []),
    )


def synthetic_configuration(versions):
    return Configuration(BASE, repository=REPOSITORY, refs=tuple(v.ref for v in versions))


def synthetic_source(name):
    graph = Graph()
    graph.add((URIRef(f"{BASE}{name}/record"), RDF.type, URIRef(f"{BASE}Record")))
    return graph


@pytest.fixture
def synthetic():
    """Holons of a project with two refs, two source holons, and two intents, built
    without the toolkit."""
    versions = [
        synthetic_version("branch", "main", "a", current=True),
        synthetic_version("tag", "v1", "b"),
    ]
    configuration = synthetic_configuration(versions)
    sources = {"issues": synthetic_source("issues"), "tests": synthetic_source("tests")}
    intents = [
        Intent("status", SHAPES.format("status"), ("tests",)),
        Intent("review", SHAPES.format("review"), ("issues", "tests")),
    ]
    return configuration, versions, build_holons(configuration, versions, sources, intents)


def registry(dataset):
    return dataset.backend.get_graph(dataset.registry_iri)


def layer(dataset, holon, predicate):
    (graph,) = registry(dataset).objects(URIRef(holon), predicate)
    return dataset.backend.get_graph(str(graph))


@pytest.fixture(scope="module")
def fprime_clone(tmp_path_factory):
    """A clone of this checkout with the F Prime model's base and capture commits tagged."""
    if shutil.which("git") is None:
        pytest.skip("git is not on the path")
    for found in (FPRIME_BASE_COMMIT, FPRIME_CAPTURE_COMMIT):
        absent = subprocess.run(
            ["git", "-C", str(ROOT), "cat-file", "-e", f"{found}^{{commit}}"],
            capture_output=True,
            check=False,
        )
        if absent.returncode:
            pytest.skip(f"commit {found} is not in this checkout's history")
    clone = tmp_path_factory.mktemp("fprime") / "clone"
    subprocess.run(
        ["git", "clone", "-q", "--no-checkout", "--shared", str(ROOT), str(clone)],
        capture_output=True,
        check=True,
    )
    git(clone, "tag", "fprime-base", FPRIME_BASE_COMMIT)
    git(clone, "tag", "fprime-capture", FPRIME_CAPTURE_COMMIT)
    return clone


@pytest.fixture(scope="module")
def fprime_refs_configuration(fprime_clone):
    if not FPRIME.is_dir():
        pytest.skip(f"no F Prime model under {ROOT}")
    text = (FPRIME / CONFIGURATION_FILE).read_text(encoding="utf-8")
    path = fprime_clone.parent / CONFIGURATION_FILE
    path.write_text(
        text.replace("[project]\n", f'[project]\nrepository = "{FPRIME_REPOSITORY}"\n', 1)
        + f'\n[tag.fprime-base]\ncommit = "{FPRIME_BASE_COMMIT}"\n'
        f'\n[tag.fprime-capture]\ncommit = "{FPRIME_CAPTURE_COMMIT}"\ncurrent = true\n',
        encoding="utf-8",
    )
    return read_configuration(path)


def fprime_sources(normative, configuration):
    return {
        "dictionary": read_dictionary(
            DATA / "instance" / "comccsds-dictionary.csv", normative, configuration
        ),
        "test-inventory": read_test_inventory(
            DATA / "trace" / "tests.csv", normative, configuration
        ),
        "test-results": read_test_results(
            DATA / "trace" / "test-results.xml", RESULTS_COMMIT, configuration
        ),
    }


FPRIME_INTENTS = [
    Intent(
        "verification-status",
        "https://example.org/weft/fprime-comccsds/intent/verification-status/shapes",
        ("test-inventory", "test-results"),
    ),
    Intent(
        "verification-task",
        "https://example.org/weft/fprime-comccsds/intent/verification-task/shapes",
        ("dictionary", "test-inventory"),
    ),
]


@pytest.fixture(scope="module")
def fprime_holons(library, fprime_clone, fprime_refs_configuration):
    from weft.versions import derive_versions

    configuration = fprime_refs_configuration
    start = time.perf_counter()
    versions = derive_versions(fprime_clone, configuration, FPRIME_PATTERNS, library)
    derived = time.perf_counter()
    current = next(version for version in versions if version.ref.current)
    sources = fprime_sources(current.normative, configuration)
    adapted = time.perf_counter()
    dataset = build_holons(configuration, versions, sources, FPRIME_INTENTS)
    built = time.perf_counter()
    timings = {"derive": derived - start, "adapt": adapted - derived, "build": built - adapted}
    return configuration, versions, dataset, timings


@needs_checkout
def test_each_tag_of_the_fprime_model_has_its_own_version_holon_naming_its_commit(fprime_holons):
    configuration, versions, dataset, _ = fprime_holons
    base = configuration.project_base()
    commits = {}
    for version in versions:
        context = layer(dataset, version_holon(base, version.ref), CGA.hasContext)
        commits[version.ref.full_name] = {
            str(value)
            for value in context.objects(URIRef(version_holon(base, version.ref)), MODEL.commit)
        }
    assert commits == {
        "refs/tags/fprime-base": {FPRIME_BASE_COMMIT},
        "refs/tags/fprime-capture": {FPRIME_CAPTURE_COMMIT},
    }
    members = set(registry(dataset).subjects(CGA.memberOf, URIRef(model_holon(base))))
    assert members == {
        URIRef(f"{base}holon/tag/fprime-base"),
        URIRef(f"{base}holon/tag/fprime-capture"),
    }


@needs_checkout
def test_only_the_capture_holon_holds_svc_comqueue_013(fprime_holons):
    configuration, versions, dataset, _ = fprime_holons
    base = configuration.project_base()
    requirement = URIRef(f"{base}requirement/SVC-COMQUEUE-013")
    held = {
        version.ref.name: (requirement, None, None)
        in layer(dataset, version_holon(base, version.ref), CGA.hasInterior)
        for version in versions
    }
    assert held == {"fprime-base": False, "fprime-capture": True}


@needs_checkout
def test_a_version_holon_registers_its_normative_graph_and_its_projection(fprime_holons):
    configuration, versions, dataset, _ = fprime_holons
    for version in versions:
        iri = version_holon(configuration.project_base(), version.ref)
        assert set(layer(dataset, iri, CGA.hasInterior)) == set(version.normative)
        assert set(layer(dataset, iri, CGA.hasProjection)) == set(version.projection.graph)
        assert len(version.projection.graph) > 0


def test_a_portal_query_from_the_model_holon_reaches_every_version_and_source_holon(synthetic):
    configuration, versions, dataset = synthetic
    model = model_holon(BASE)
    expected = {
        version_holon(BASE, versions[0].ref),
        version_holon(BASE, versions[1].ref),
        source_holon(BASE, "issues"),
        source_holon(BASE, "tests"),
    }
    assert {portal.target_iri for portal in dataset.find_portals_from(model)} == expected
    for target in expected:
        (portal,) = dataset.find_path(model, target)
        assert portal.portal_type == str(CGA.IconPortal)


def test_a_version_holons_portal_is_labeled_with_its_ref(synthetic):
    _, versions, dataset = synthetic
    labels = {
        portal.target_iri: portal.label for portal in dataset.find_portals_from(model_holon(BASE))
    }
    assert labels[version_holon(BASE, versions[1].ref)] == "refs/tags/v1"
    assert labels[source_holon(BASE, "tests")] == "tests"


def test_the_model_holons_interior_describes_the_project_its_refs_and_its_intents(synthetic):
    _, versions, dataset = synthetic
    model = URIRef(model_holon(BASE))
    interior = layer(dataset, model, CGA.hasInterior)
    refs = {
        str(interior.value(ref, MODEL.refName)): str(interior.value(ref, MODEL.commit))
        for ref in interior.objects(model, MODEL.recordedRef)
    }
    assert refs == {"refs/heads/main": "a" * 40, "refs/tags/v1": "b" * 40}
    assert list(interior.objects(model, MODEL.currentRef)) == [
        URIRef(version_holon(BASE, versions[0].ref))
    ]
    assert interior.value(model, MODEL.project) == URIRef(BASE)
    assert interior.value(model, MODEL.repository) == URIRef(REPOSITORY)
    capabilities = set(interior.subjects(RDF.type, CGA.Capability))
    assert capabilities == set(interior.objects(model, CGA.providesCapability))
    assert {str(interior.value(c, RDFS.label)) for c in capabilities} == {"status", "review"}
    review = URIRef(holons.capability(BASE, "review"))
    assert interior.value(review, CGA.producesOutput) == URIRef(SHAPES.format("review"))
    assert set(interior.objects(review, CGA.requiresInput)) == {
        URIRef(source_holon(BASE, "issues")),
        URIRef(source_holon(BASE, "tests")),
    }


def test_the_model_and_version_holons_carry_the_holon_types_of_decision_0010(synthetic):
    _, versions, dataset = synthetic
    types = registry(dataset)
    assert set(types.objects(URIRef(model_holon(BASE)), RDF.type)) == {
        CGA.Holon,
        CGA.IndexHolon,
        CGA.PersistentHolon,
    }
    for holon in (version_holon(BASE, versions[0].ref), source_holon(BASE, "tests")):
        assert set(types.objects(URIRef(holon), RDF.type)) == {CGA.Holon, CGA.DataHolon}


def test_every_holon_portal_and_layer_graph_is_minted_under_the_projects_base(synthetic):
    _, _, dataset = synthetic
    graph = registry(dataset)
    minted = (
        set(graph.subjects(RDF.type, CGA.Holon))
        | set(graph.subjects(CGA.sourceHolon, None))
        | {
            value
            for predicate in (CGA.hasInterior, CGA.hasBoundary, CGA.hasProjection, CGA.hasContext)
            for value in graph.objects(None, predicate)
        }
    )
    assert len(minted) == 5 + 4 + 12
    assert sorted(str(iri) for iri in minted if not str(iri).startswith(BASE)) == []


def test_versions_that_are_not_one_per_recorded_ref_are_refused(synthetic):
    configuration, versions, _ = synthetic
    with pytest.raises(ValueError, match="not one per recorded ref"):
        build_holons(configuration, versions[:1], {})


def test_an_intent_that_reads_a_source_holon_not_given_is_refused(synthetic):
    configuration, versions, _ = synthetic
    intent = Intent("status", SHAPES.format("status"), ("tests",))
    with pytest.raises(ValueError, match=r"intent 'status' reads source holons \['tests'\]"):
        build_holons(configuration, versions, {}, [intent])
    with pytest.raises(ValueError, match=r"intents \['status'\] are given more than once"):
        build_holons(configuration, versions, {"tests": Graph()}, [intent, intent])


def test_a_sealed_portal_and_a_portal_that_is_not_traversable_are_not_traversed(synthetic):
    _, versions, dataset = synthetic
    main, v1 = (version_holon(BASE, version.ref) for version in versions)
    sealed = holons.add_portal(dataset, f"{main}/portal/v1", main, v1, "sealed", sealed=True)
    closed = f"{v1}/portal/main"
    holons.add_portal(dataset, closed, v1, main, "closed", traversable=False)
    before = {holon: set(layer(dataset, holon, CGA.hasInterior)) for holon in (main, v1)}
    for source, target, portal in ((main, v1, sealed), (v1, main, closed)):
        assert dataset.find_path(source, target) is None
        with pytest.raises(SealedPortalError) as refused:
            dataset.traverse(source, target, validate=False)
        assert refused.value.portal_iri == portal
    after = {holon: set(layer(dataset, holon, CGA.hasInterior)) for holon in (main, v1)}
    assert after == before
    boundary = layer(dataset, main, CGA.hasBoundary)
    assert set(boundary.objects(URIRef(sealed), RDF.type)) == {CGA.SealedPortal}
    (value,) = layer(dataset, v1, CGA.hasBoundary).objects(URIRef(closed), CGA.isTraversable)
    assert value == Literal(False) and value.datatype == BOOLEAN


def suspended_template(dataset):
    model, tests = model_holon(BASE), source_holon(BASE, "tests")
    template = f"{model}/template/status/tests"
    served = holons.capability(BASE, "status")
    holons.add_template(
        dataset,
        template,
        model,
        tests,
        "CONSTRUCT { ?s ?p ?o } WHERE { ?s ?p ?o }",
        served,
        "status from tests",
        traversable=False,
    )
    return template, served


def test_holonic_refuses_a_suspended_template_and_injects_nothing(synthetic):
    _, _, dataset = synthetic
    template, served = suspended_template(dataset)
    target = f"{BASE}holon/working"
    with pytest.raises(SealedPortalError, match=template) as refused:
        dataset.traverse_template(template, target, validate=False)
    assert refused.value.portal_iri == template
    assert len(dataset.backend.get_graph(f"{target}/interior")) == 0
    assert [found.iri for found in dataset.find_portal_templates(capability=served)] == [template]


def test_the_registry_with_a_suspended_template_has_no_violation_of_holonics_shapes(synthetic):
    _, _, dataset = synthetic
    template, _ = suspended_template(dataset)
    graph = registry(dataset)
    shapes = dataset.backend.get_graph("urn:holonic:ontology:cga-shapes")
    _, report, _ = validate(graph, shacl_graph=shapes, advanced=True, allow_infos=True)
    assert list(report.subjects(SH.resultSeverity, SH.Violation)) == []
    assert set(graph.objects(URIRef(template), RDF.type)) == {CGA.PortalTemplate}
    (value,) = graph.objects(URIRef(template), CGA.isTraversable)
    assert value == Literal(False) and value.datatype == BOOLEAN


def test_membrane_validation_names_a_requirement_without_a_verification_method(library, repository):
    from weft.versions import derive_versions

    directory, first, _ = repository
    configuration = pump_configuration(directory, first)
    versions = derive_versions(directory, configuration, ["*.sysml"], library)
    dataset = build_holons(configuration, versions, {})
    unverified = {
        version.ref.name: {
            violation.focus_node
            for violation in dataset.validate_membrane(
                version_holon(BASE, version.ref)
            ).shape_violations
            if violation.message == "A requirement has no verification method."
        }
        for version in versions
    }
    assert unverified == {"main": set(), "v1": {f"{BASE}requirement/P-1"}}
    counts = dataset.validate_membrane(version_holon(BASE, versions[1].ref)).focus_node_counts
    assert counts[str(WSH.RequirementVerificationMethodShape)] == 1


def test_a_baseline_tag_that_resolves_to_another_commit_fails_the_derivation(library, repository):
    from weft.versions import derive_versions

    directory, first, second = repository
    configuration = pump_configuration(directory, second)
    with pytest.raises(
        RefError, match=rf'tag\."v1"\.commit records {second}, but refs/tags/v1 resolves to {first}'
    ):
        derive_versions(directory, configuration, ["*.sysml"], library)


def test_a_recorded_ref_that_does_not_resolve_fails_naming_it(library, repository):
    from weft.versions import derive_versions

    directory, first, _ = repository
    git(directory, "tag", "-d", "v1")
    with pytest.raises(RefError, match="refs/tags/v1 does not resolve to a commit"):
        derive_versions(directory, pump_configuration(directory, first), ["*.sysml"], library)


def test_sources_are_read_at_the_commit_and_not_from_the_working_tree(repository):
    directory, first, _ = repository
    (directory / "pump.sysml").write_text("package Changed;\n", encoding="utf-8")
    assert sources_at(directory, first, ["*.sysml"]) == [("pump.sysml", FIRST_MODEL)]


def test_a_source_is_read_without_its_byte_order_mark_and_with_lf_line_ends(repository):
    directory, _, _ = repository
    subdirectory = directory / "models"
    subdirectory.mkdir()
    head = commit(directory, "﻿package A;\r\npackage B;\rpackage C;\n", "CRLF", "models/a.sysml")
    commit(directory, "package Z;\n", "Other", "models/deeper.txt")
    assert sources_at(subdirectory, head, ["*.sysml"]) == [
        ("a.sysml", "package A;\npackage B;\npackage C;\n")
    ]
    assert sources_at(directory, head, ["models/*.sysml"]) == [
        ("models/a.sysml", "package A;\npackage B;\npackage C;\n")
    ]
    assert sources_at(directory, head, ["*.sysml"]) == [("pump.sysml", SECOND_MODEL)]


def test_a_ref_with_no_source_fails(repository):
    directory, first, _ = repository
    with pytest.raises(RefError, match="matches"):
        sources_at(directory, first, ["*.kerml"])


@needs_checkout
def test_the_dictionary_source_holon_holds_the_drop_count_channels(fprime_holons):
    configuration, versions, dataset, _ = fprime_holons
    base = configuration.project_base()
    interior = layer(dataset, source_holon(base, "dictionary"), CGA.hasInterior)
    (current,) = (version for version in versions if version.ref.current)
    model = layer(dataset, version_holon(base, current.ref), CGA.hasInterior)
    satisfying = {
        feature
        for claim in model.subjects(
            TOOLKIT_PROPERTY.satisfiedRequirement, URIRef(f"{base}requirement/SVC-COMQUEUE-013")
        )
        for feature in model.objects(claim, TOOLKIT_PROPERTY.satisfyingFeature)
    }
    channels = {
        str(interior.value(channel, DICTIONARY.name))
        for channel in interior.subjects(DICTIONARY.definedBy, None)
        if (channel, RDF.type, DICTIONARY.TelemetryChannel) in interior
        and interior.value(channel, DICTIONARY.definedBy) in satisfying
    }
    assert DROP_COUNT_CHANNELS <= channels


@needs_checkout
def test_the_test_inventory_source_holon_tags_five_tests_with_svc_comqueue_013(fprime_holons):
    configuration, _, dataset, _ = fprime_holons
    base = configuration.project_base()
    interior = layer(dataset, source_holon(base, "test-inventory"), CGA.hasInterior)
    tagged = {
        str(interior.value(test, TEST.name))
        for test in interior.subjects(
            TEST.taggedWith, URIRef(f"{base}requirement/SVC-COMQUEUE-013")
        )
    }
    assert tagged == TAGGED_TESTS


@needs_checkout
def test_the_test_result_source_holon_holds_each_tests_outcome_and_commit(fprime_holons):
    configuration, _, dataset, _ = fprime_holons
    interior = layer(
        dataset, source_holon(configuration.project_base(), "test-results"), CGA.hasInterior
    )
    tests = {
        str(interior.value(test, TEST.name)): test
        for test in interior.subjects(RDF.type, TEST.Test)
    }
    assert set(tests) == TAGGED_TESTS
    commit_iri = URIRef(f"{configuration.key_base('commit')}{RESULTS_COMMIT}")
    for test in tests.values():
        assert interior.value(test, TEST.outcome) is not None
        assert interior.value(test, TEST.ranAt) == commit_iri


@needs_checkout
def test_the_fprime_holons_use_every_model_term_and_each_holon_kind(fprime_holons):
    configuration, versions, dataset, _ = fprime_holons
    base = configuration.project_base()
    declared = Graph().parse(MODEL_VOCABULARY, format="turtle")
    terms = {
        term
        for kind in (OWL.ObjectProperty, OWL.DatatypeProperty)
        for term in declared.subjects(RDF.type, kind)
    }
    graphs = [layer(dataset, model_holon(base), CGA.hasInterior)] + [
        layer(dataset, version_holon(base, version.ref), CGA.hasContext) for version in versions
    ]
    used = {predicate for graph in graphs for _, predicate, _ in graph}
    assert terms and terms <= used
    for graph in graphs:
        for _, predicate, value in graph:
            if predicate in terms:
                expected = declared.value(predicate, RDFS.range)
                if expected == STRING:
                    assert isinstance(value, Literal) and value.datatype in (None, STRING)
                else:
                    assert isinstance(value, URIRef), (predicate, value)
    kinds = registry(dataset)
    for holon_type in (CGA.IndexHolon, CGA.PersistentHolon, CGA.DataHolon, CGA.IconPortal):
        assert (None, RDF.type, holon_type) in kinds, holon_type
    assert len(list(kinds.subjects(RDF.type, CGA.IconPortal))) == 5
    interior = layer(dataset, model_holon(base), CGA.hasInterior)
    assert len(set(interior.subjects(RDF.type, CGA.Capability))) == len(FPRIME_INTENTS)


@needs_checkout
def test_building_the_fprime_holons_takes_a_bounded_time(fprime_holons):
    _, _, _, timings = fprime_holons
    assert sum(timings.values()) < FPRIME_HOLONS_SECONDS, timings
