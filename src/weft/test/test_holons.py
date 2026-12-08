"""Version holons, source holons, and the model holon (docs/SPEC.md R6.1 to R6.6)."""

import shutil
import subprocess
import time
from pathlib import Path

import pytest
from holonic import SealedPortalError
from pyshacl import validate
from rdflib import OWL, RDF, RDFS, Graph, Literal, Namespace, URIRef

from weft import holons, profile
from weft.adapters import read_dictionary, read_test_inventory, read_test_results
from weft.configuration import (
    CONFIGURATION_FILE,
    Configuration,
    RecordedRef,
    read_configuration,
)
from weft.holons import (
    Intent,
    Source,
    Version,
    build_holons,
    model_holon,
    policy_boundary,
    source_holon,
    version_holon,
)
from weft.projection import Projection
from weft.refs import RefError, resolve, sources_at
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
FPRIME_PATTERNS = ("models/fprime-comccsds/*.sysml",)
FPRIME_BUILD_SECONDS = 10
FPRIME_COMPONENT_ANNOTATIONS = 13
COMPONENT_METADATA = """
    SELECT ?usage ?element WHERE {
        ?usage tk:metadataDefinition/tk:qualifiedName "WeftProfile::Component" ;
            tk:annotatedElement ?element .
    }
"""
DATA = ROOT / "data" / "fprime-comccsds"
BEFORE_PULL_REQUEST_6174 = DATA / "at" / "fbdc473"
AT_PULL_REQUEST_6174 = DATA / "at" / "fa2fe56"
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


def synthetic_source(name, resolved_against=None):
    graph = Graph()
    graph.add((URIRef(f"{BASE}{name}/record"), RDF.type, URIRef(f"{BASE}Record")))
    return Source(graph, resolved_against)


@pytest.fixture
def synthetic():
    """Holons of a project with two refs, of which the tag is current, two source holons,
    and two intents, built without the toolkit."""
    versions = [
        synthetic_version("branch", "main", "a"),
        synthetic_version("tag", "v1", "b", current=True),
    ]
    configuration = synthetic_configuration(versions)
    sources = {
        "issues": synthetic_source("issues"),
        "tests": synthetic_source("tests", versions[1].ref),
    }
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
    """A clone of this checkout with the F Prime model's base and capture commits tagged and
    ``main`` at the checkout's commit."""
    if shutil.which("git") is None:
        pytest.skip("git is not on the path")
    if not FPRIME.is_dir():
        pytest.skip(f"no F Prime model under {ROOT}")
    for found in ("HEAD", FPRIME_BASE_COMMIT, FPRIME_CAPTURE_COMMIT):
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
    git(clone, "tag", "-f", "fprime-base", FPRIME_BASE_COMMIT)
    git(clone, "tag", "-f", "fprime-capture", FPRIME_CAPTURE_COMMIT)
    git(clone, "update-ref", "refs/heads/main", git(ROOT, "rev-parse", "HEAD"))
    return clone


def fprime_sources(versions, configuration):
    """The demonstration's source holons, each named by its extraction and resolved against
    the ref the demonstration pairs it with (docs/outreach/openmbee-2027-proposal.md)."""
    base, capture, main = (
        next(version for version in versions if version.ref.name == name)
        for name in ("fprime-base", "fprime-capture", "main")
    )
    before_dictionary = BEFORE_PULL_REQUEST_6174 / "instance" / "comccsds-dictionary.csv"
    before_inventory = BEFORE_PULL_REQUEST_6174 / "trace" / "tests.csv"
    at_dictionary = AT_PULL_REQUEST_6174 / "instance" / "comccsds-dictionary.csv"

    def dictionary(path, version):
        return Source(read_dictionary(path, version.normative, configuration), version.ref)

    def inventory(path, version):
        return Source(read_test_inventory(path, version.normative, configuration), version.ref)

    return {
        "dictionary-fbdc473": dictionary(before_dictionary, base),
        "test-inventory-fbdc473": inventory(before_inventory, base),
        "dictionary-fa2fe56": dictionary(at_dictionary, capture),
        "test-inventory-fbdc473-fprime-capture": inventory(before_inventory, capture),
        "test-inventory-433db6e": inventory(DATA / "trace" / "tests.csv", main),
        "test-results-fa2fe56": Source(
            read_test_results(DATA / "trace" / "test-results.xml", RESULTS_COMMIT, configuration)
        ),
    }


FPRIME_PAIRING = {
    "dictionary-fbdc473": "fprime-base",
    "test-inventory-fbdc473": "fprime-base",
    "dictionary-fa2fe56": "fprime-capture",
    "test-inventory-fbdc473-fprime-capture": "fprime-capture",
    "test-inventory-433db6e": "main",
}
FPRIME_INTENTS = [
    Intent(
        "verification-status",
        "https://example.org/weft/fprime-comccsds/intent/verification-status/shapes",
        ("test-inventory-433db6e", "test-results-fa2fe56"),
    ),
    Intent(
        "verification-task",
        "https://example.org/weft/fprime-comccsds/intent/verification-task/shapes",
        ("dictionary-fa2fe56", "test-inventory-fbdc473-fprime-capture"),
    ),
]


@pytest.fixture(scope="module")
def fprime_holons(library, fprime_clone):
    from weft.versions import derive_versions

    configuration = read_configuration(FPRIME / CONFIGURATION_FILE, profile.CONFIGURATION)
    versions = derive_versions(
        fprime_clone, configuration, FPRIME_PATTERNS, library, [profile.source()]
    )
    sources = fprime_sources(versions, configuration)
    start = time.perf_counter()
    dataset = build_holons(configuration, versions, sources, FPRIME_INTENTS)
    built = time.perf_counter() - start
    return configuration, versions, dataset, built


def resolved_against(dataset, base, name):
    interior = layer(dataset, model_holon(base), CGA.hasInterior)
    return interior.value(URIRef(source_holon(base, name)), MODEL.resolvedAgainst)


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
        "refs/heads/main": {git(ROOT, "rev-parse", "HEAD")},
        "refs/tags/fprime-base": {FPRIME_BASE_COMMIT},
        "refs/tags/fprime-capture": {FPRIME_CAPTURE_COMMIT},
    }
    members = set(registry(dataset).subjects(CGA.memberOf, URIRef(model_holon(base))))
    assert members == {
        URIRef(f"{base}holon/branch/main"),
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
    assert held == {"main": True, "fprime-base": False, "fprime-capture": True}


@needs_checkout
def test_the_profiles_component_shapes_reach_each_component_of_the_capture_ref(fprime_holons):
    configuration, versions, dataset, _ = fprime_holons
    (capture,) = (version for version in versions if version.ref.name == "fprime-capture")
    stereotyped = {
        (usage, element)
        for usage, element in capture.normative.query(
            COMPONENT_METADATA, initNs={"tk": TOOLKIT_PROPERTY}
        )
    }
    result = dataset.validate_membrane(version_holon(configuration.project_base(), capture.ref))
    assert len(stereotyped) == FPRIME_COMPONENT_ANNOTATIONS
    assert result.focus_node_counts[str(WSH.ComponentBearerShape)] == len(stereotyped)
    assert result.focus_node_counts[str(WSH.StereotypedElementShortNameShape)] >= len(
        {element for _, element in stereotyped}
    )
    assert result.violations == []


@needs_checkout
def test_no_model_file_at_a_recorded_ref_imports_the_stand_in_profile(fprime_holons):
    _, versions, _, _ = fprime_holons
    for version in versions:
        for name, text in sources_at(ROOT, version.commit, ["models/*/*.sysml"]):
            assert "StandInProfile" not in text, (version.ref.name, name)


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


def test_a_version_holons_context_names_its_ref_and_commit(synthetic):
    _, versions, dataset = synthetic
    for version in versions:
        holon = URIRef(version_holon(BASE, version.ref))
        assert set(layer(dataset, holon, CGA.hasContext)) == {
            (holon, MODEL.refName, Literal(version.ref.full_name)),
            (holon, MODEL.commit, Literal(version.commit)),
        }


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
        URIRef(version_holon(BASE, versions[1].ref))
    ]
    assert list(interior.objects(model, MODEL.project)) == [URIRef(f"{BASE}project")]
    assert interior.value(model, MODEL.repository) == URIRef(REPOSITORY)
    assert set(interior.subject_objects(MODEL.resolvedAgainst)) == {
        (URIRef(source_holon(BASE, "tests")), URIRef(version_holon(BASE, versions[1].ref)))
    }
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
    assert len(minted) == 5 + 4 + 11
    assert sorted(str(iri) for iri in minted if not str(iri).startswith(BASE)) == []


def test_every_version_holon_registers_the_one_policy_boundary_graph(synthetic):
    _, versions, dataset = synthetic
    main, v1 = (version_holon(BASE, version.ref) for version in versions)
    boundaries = {
        holon: set(registry(dataset).objects(URIRef(holon), CGA.hasBoundary))
        for holon in (main, v1)
    }
    assert boundaries == {holon: {URIRef(policy_boundary(BASE))} for holon in (main, v1)}
    policy = dataset.backend.get_graph(policy_boundary(BASE))
    assert (WSH.RequirementVerificationMethodShape, RDF.type, SH.NodeShape) in policy
    dataset.remove_holon(main)
    assert set(dataset.backend.get_graph(policy_boundary(BASE))) == set(policy)
    assert set(registry(dataset).objects(URIRef(v1), CGA.hasBoundary)) == {
        URIRef(policy_boundary(BASE))
    }


def test_the_minted_iris_and_labels_are_the_contracts():
    versions = [
        synthetic_version("branch", "feature/x", "a", current=True),
        synthetic_version("tag", "v1", "b"),
    ]
    sources = {"issues": synthetic_source("issues", versions[0].ref)}
    intents = [Intent("status", SHAPES.format("status"), ("issues",))]
    dataset = build_holons(synthetic_configuration(versions), versions, sources, intents)
    graph = registry(dataset)
    interior = layer(dataset, "https://example.org/pump/holon/model", CGA.hasInterior)
    minted = {
        str(term)
        for triples in (graph, interior)
        for triple in triples
        for term in triple
        if isinstance(term, URIRef) and str(term).startswith(BASE)
    } - {SHAPES.format("status")}
    assert minted == {
        "https://example.org/pump/project",
        "https://example.org/pump/holon/model",
        "https://example.org/pump/holon/model/interior",
        "https://example.org/pump/holon/model/boundary",
        "https://example.org/pump/holon/model/portal/branch/feature%2Fx",
        "https://example.org/pump/holon/model/portal/tag/v1",
        "https://example.org/pump/holon/model/portal/source/issues",
        "https://example.org/pump/holon/model/capability/status",
        "https://example.org/pump/holon/boundary/policy",
        "https://example.org/pump/holon/branch/feature%2Fx",
        "https://example.org/pump/holon/branch/feature%2Fx/interior",
        "https://example.org/pump/holon/branch/feature%2Fx/projection",
        "https://example.org/pump/holon/branch/feature%2Fx/context",
        "https://example.org/pump/holon/tag/v1",
        "https://example.org/pump/holon/tag/v1/interior",
        "https://example.org/pump/holon/tag/v1/projection",
        "https://example.org/pump/holon/tag/v1/context",
        "https://example.org/pump/holon/source/issues",
        "https://example.org/pump/holon/source/issues/interior",
    }
    labels = {
        str(holon): str(graph.value(holon, RDFS.label))
        for holon in graph.subjects(RDF.type, CGA.Holon)
    }
    assert labels == {
        "https://example.org/pump/holon/model": "Model of https://example.org/pump/",
        "https://example.org/pump/holon/branch/feature%2Fx": "refs/heads/feature/x",
        "https://example.org/pump/holon/tag/v1": "refs/tags/v1",
        "https://example.org/pump/holon/source/issues": "issues",
    }


@pytest.mark.parametrize(
    "names", [["main"], ["main", "v2"], ["main", "v1", "v1"]], ids=["fewer", "other", "more"]
)
def test_versions_that_are_not_one_per_recorded_ref_are_refused(synthetic, names):
    configuration, versions, _ = synthetic
    given = [*versions[:1], *(synthetic_version("tag", name, "c") for name in names[1:])]
    with pytest.raises(ValueError, match="not one per recorded ref"):
        build_holons(configuration, given, {})


def test_a_source_resolved_against_a_ref_not_recorded_is_refused(synthetic):
    configuration, versions, _ = synthetic
    other = synthetic_version("tag", "v2", "c")
    with pytest.raises(ValueError, match=r"source 'tests' was resolved against refs/tags/v2"):
        build_holons(configuration, versions, {"tests": synthetic_source("tests", other.ref)})


def test_an_intent_that_reads_a_source_holon_not_given_is_refused(synthetic):
    configuration, versions, _ = synthetic
    intent = Intent("status", SHAPES.format("status"), ("tests",))
    with pytest.raises(ValueError, match=r"intent 'status' reads source holons \['tests'\]"):
        build_holons(configuration, versions, {}, [intent])
    with pytest.raises(ValueError, match=r"intents \['status'\] are given more than once"):
        build_holons(configuration, versions, {"tests": Source(Graph())}, [intent, intent])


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
    for holon in (main, v1):
        assert set(registry(dataset).objects(URIRef(holon), CGA.hasBoundary)) == {
            URIRef(policy_boundary(BASE)),
            URIRef(f"{holon}/boundary"),
        }
    boundary = dataset.backend.get_graph(f"{main}/boundary")
    assert set(boundary.objects(URIRef(sealed), RDF.type)) == {CGA.SealedPortal}
    boundary = dataset.backend.get_graph(f"{v1}/boundary")
    (value,) = boundary.objects(URIRef(closed), CGA.isTraversable)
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


def test_a_template_is_declared_in_the_boundary_graph_of_the_holon_offering_it(synthetic):
    _, _, dataset = synthetic
    template, _ = suspended_template(dataset)
    model = URIRef(model_holon(BASE))
    boundary = URIRef(f"{model}/boundary")
    assert set(registry(dataset).objects(model, CGA.hasBoundary)) == {boundary}
    assert set(dataset.backend.get_graph(str(boundary)).objects(URIRef(template), RDF.type)) == {
        CGA.PortalTemplate
    }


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


def refuse_to_export(*arguments):
    raise AssertionError("the toolkit ran before every ref was resolved")


def test_a_baseline_tag_that_resolves_to_another_commit_fails_the_derivation(
    library, repository, monkeypatch
):
    from weft import versions

    directory, first, second = repository
    configuration = pump_configuration(directory, second)
    monkeypatch.setattr(versions, "export_texts", refuse_to_export)
    with pytest.raises(
        RefError, match=rf'tag\."v1"\.commit records {second}, but refs/tags/v1 resolves to {first}'
    ):
        versions.derive_versions(directory, configuration, ["*.sysml"], library)


def test_a_recorded_ref_that_does_not_resolve_fails_naming_it(library, repository):
    from weft.versions import derive_versions

    directory, first, _ = repository
    git(directory, "tag", "-d", "v1")
    with pytest.raises(RefError, match="no commit in .* is named refs/tags/v1$"):
        derive_versions(directory, pump_configuration(directory, first), ["*.sysml"], library)
    git(directory, "branch", "-m", "main", "trunk")
    with pytest.raises(RefError, match="is named refs/heads/main or refs/remotes/origin/main$"):
        resolve(directory, RecordedRef("branch", "main"))


def test_a_branch_without_a_local_branch_resolves_to_origins(repository, tmp_path):
    directory, first, second = repository
    git(directory, "branch", "feature", first)
    clone = tmp_path / "clone"
    subprocess.run(
        ["git", "clone", "-q", "--no-checkout", str(directory), str(clone)],
        capture_output=True,
        check=True,
    )
    assert git(clone, "for-each-ref", "--format=%(refname)", "refs/heads/feature") == ""
    assert resolve(clone, RecordedRef("branch", "feature")) == first
    git(clone, "update-ref", "refs/heads/feature", second)
    assert resolve(clone, RecordedRef("branch", "feature")) == second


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
    (subdirectory / "sub").mkdir()
    deeper = commit(directory, "package D;\n", "Deeper", "models/sub/d.sysml")
    assert [name for name, _ in sources_at(directory, deeper, ["models/*"])] == [
        "models/a.sysml",
        "models/deeper.txt",
    ]
    assert sources_at(directory, head, ["*.sysml"]) == [("pump.sysml", SECOND_MODEL)]


def test_a_ref_with_no_source_fails(repository):
    directory, first, _ = repository
    with pytest.raises(RefError, match="matches"):
        sources_at(directory, first, ["*.kerml"])


def test_a_source_pattern_with_a_recursive_wildcard_is_refused(repository):
    directory, first, _ = repository
    with pytest.raises(RefError, match=r"\['models/\*\*/\*\.sysml'\] contain \*\*"):
        sources_at(directory, first, ["*.sysml", "models/**/*.sysml"])


def commit_entry(directory, mode, blob, path, message):
    """Commit the tree entry ``path``, in bytes, of ``mode`` and ``blob`` from the index alone."""
    subprocess.run(
        ["git", "-C", str(directory), "update-index", "-z", "--index-info"],
        input=f"{mode} {blob}\t".encode("ascii") + path + b"\0",
        capture_output=True,
        check=True,
    )
    git(directory, "commit", "-q", "-m", message)
    return git(directory, "rev-parse", "HEAD")


def test_a_selected_path_that_is_not_utf8_is_refused(repository):
    directory, _, second = repository
    blob = git(directory, "rev-parse", f"{second}:pump.sysml")
    head = commit_entry(directory, "100644", blob, b"p\xffmp.sysml", "A path that is not UTF-8")
    assert sources_at(directory, head, ["pump.sysml"]) == [("pump.sysml", SECOND_MODEL)]
    with pytest.raises(RefError, match=f"the path 'p\\\\udcffmp.sysml' at {head} is not UTF-8"):
        sources_at(directory, head, ["*.sysml"])


def test_a_selected_file_whose_contents_are_not_utf8_is_refused(repository):
    directory, _, _ = repository
    (directory / "valve.sysml").write_bytes(b"package V\xe4lve;\n")
    git(directory, "add", "valve.sysml")
    git(directory, "commit", "-q", "-m", "Contents that are not UTF-8")
    head = git(directory, "rev-parse", "HEAD")
    assert sources_at(directory, head, ["pump.sysml"]) == [("pump.sysml", SECOND_MODEL)]
    with pytest.raises(RefError, match="^valve.sysml is not UTF-8$"):
        sources_at(directory, head, ["*.sysml"])


def test_a_selected_file_committed_as_a_symbolic_link_is_refused(repository):
    directory, _, _ = repository
    link = subprocess.run(
        ["git", "-C", str(directory), "hash-object", "-w", "--stdin"],
        input=b"pump.sysml",
        capture_output=True,
        check=True,
    )
    blob = link.stdout.decode("ascii").strip()
    head = commit_entry(directory, "120000", blob, b"link.sysml", "A symbolic link")
    assert sources_at(directory, head, ["pump.sysml"]) == [("pump.sysml", SECOND_MODEL)]
    with pytest.raises(RefError, match=f"the source 'link.sysml' at {head} is a symbolic link"):
        sources_at(directory, head, ["*.sysml"])


@needs_checkout
def test_each_source_holon_names_the_version_holon_the_demonstration_pairs_it_with(
    fprime_holons,
):
    configuration, _, dataset, _ = fprime_holons
    base = configuration.project_base()
    interior = layer(dataset, model_holon(base), CGA.hasInterior)
    assert dict(interior.subject_objects(MODEL.resolvedAgainst)) == {
        URIRef(source_holon(base, source)): URIRef(f"{base}holon/{kind}/{ref}")
        for source, ref in FPRIME_PAIRING.items()
        for kind in ("branch" if ref == "main" else "tag",)
    }
    assert resolved_against(dataset, base, "test-results-fa2fe56") is None


@needs_checkout
def test_only_the_captured_refs_dictionary_holds_the_drop_count_channels(fprime_holons):
    configuration, _, dataset, _ = fprime_holons
    base = configuration.project_base()
    held = {}
    for name in ("dictionary-fbdc473", "dictionary-fa2fe56"):
        interior = layer(dataset, source_holon(base, name), CGA.hasInterior)
        held[name] = DROP_COUNT_CHANNELS & {
            str(value) for value in interior.objects(None, DICTIONARY.name)
        }
    assert held == {"dictionary-fbdc473": set(), "dictionary-fa2fe56": DROP_COUNT_CHANNELS}
    for name in ("test-inventory-fbdc473", "test-inventory-fbdc473-fprime-capture"):
        interior = layer(dataset, source_holon(base, name), CGA.hasInterior)
        assert list(interior.objects(None, TEST.taggedWith)) == [], name


@needs_checkout
def test_the_dictionary_source_holon_holds_the_drop_count_channels(fprime_holons):
    configuration, versions, dataset, _ = fprime_holons
    base = configuration.project_base()
    interior = layer(dataset, source_holon(base, "dictionary-fa2fe56"), CGA.hasInterior)
    model = layer(dataset, resolved_against(dataset, base, "dictionary-fa2fe56"), CGA.hasInterior)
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
    interior = layer(dataset, source_holon(base, "test-inventory-433db6e"), CGA.hasInterior)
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
        dataset,
        source_holon(configuration.project_base(), "test-results-fa2fe56"),
        CGA.hasInterior,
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
    assert {str(ref.kind) for ref in configuration.refs} == {"branch", "tag"}
    assert len(list(kinds.subjects(RDF.type, CGA.IconPortal))) == len(versions) + 6
    interior = layer(dataset, model_holon(base), CGA.hasInterior)
    assert len(set(interior.subjects(RDF.type, CGA.Capability))) == len(FPRIME_INTENTS)


@needs_checkout
def test_building_the_fprime_holons_takes_a_bounded_time(fprime_holons):
    _, _, _, built = fprime_holons
    assert built < FPRIME_BUILD_SECONDS
