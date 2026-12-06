"""The dictionary, test inventory, and test result adapters (docs/SPEC.md R5.1 to R5.3)."""

from pathlib import Path

import pytest
from rdflib import OWL, RDF, RDFS, Graph, Literal, URIRef

from weft import vocabulary
from weft.adapters import (
    SYSML,
    AdapterError,
    UnresolvedKey,
    read_dictionary,
    read_test_inventory,
    read_test_results,
)
from weft.adapters import vocabulary as adapter_vocabulary
from weft.configuration import Configuration, ConfigurationError
from weft.normative import resolve_key
from weft.test._checkout import ROOT, needs_checkout
from weft.vocabulary import ADAPTER, TOOLKIT_PROPERTY

DATA = ROOT / "data" / "fprime-comccsds"
DICTIONARY = DATA / "instance" / "comccsds-dictionary.csv"
INVENTORY = DATA / "trace" / "tests.csv"
RESULTS = DATA / "trace" / "test-results.xml"
RESULTS_COMMIT = "fa2fe5654e386171111cc659cefaa13afd4e9e09"
REQUIREMENT = "SVC-COMQUEUE-013"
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
STRING = URIRef("http://www.w3.org/2001/XMLSchema#string")
VOCABULARY_STATUS = URIRef("http://www.w3.org/2003/06/sw-vocab-status/ns#term_status")
BASE = "https://example.org/test/"
CONFIGURATION = Configuration(
    BASE,
    {},
    {kind: f"{BASE}{kind}/" for kind in ("command", "event", "telemetry", "test", "commit")},
)
COMMIT = "0123456789abcdef0123456789abcdef01234567"


def model(**short_names):
    """Return a normative graph holding one element per IRI, typed and short-named."""
    graph = Graph()
    for local, (metaclass, short_name) in short_names.items():
        element = URIRef(f"{BASE}element/{local}")
        graph.add((element, RDF.type, SYSML[metaclass]))
        graph.add((element, TOOLKIT_PROPERTY.declaredShortName, Literal(short_name)))
    return graph


def element(local):
    return URIRef(f"{BASE}element/{local}")


def write(directory: Path, name: str, text: str) -> Path:
    path = directory / name
    path.write_text(text, encoding="utf-8")
    return path


def names(graph, cls, predicate=None, target=None):
    return {
        str(graph.value(record, ADAPTER.name))
        for record in graph.subjects(RDF.type, cls)
        if predicate is None or (record, predicate, target) in graph
    }


def satisfying_elements(normative, requirement):
    return {
        feature
        for claim in normative.subjects(TOOLKIT_PROPERTY.satisfiedRequirement, requirement)
        for feature in normative.objects(claim, TOOLKIT_PROPERTY.satisfyingFeature)
    }


def requirement_iri(normative, short_name):
    (found,) = {
        subject
        for subject in normative.subjects(TOOLKIT_PROPERTY.declaredShortName, Literal(short_name))
        if (subject, RDF.type, SYSML.RequirementUsage) in normative
    }
    return found


@pytest.fixture(scope="module")
def fprime_dictionary(fprime_graph, fprime_configuration):
    return read_dictionary(DICTIONARY, fprime_graph, fprime_configuration)


@pytest.fixture(scope="module")
def fprime_inventory(fprime_graph, fprime_configuration):
    return read_test_inventory(INVENTORY, fprime_graph, fprime_configuration)


@pytest.fixture(scope="module")
def fprime_results(fprime_configuration):
    return read_test_results(RESULTS, RESULTS_COMMIT, fprime_configuration)


@needs_checkout
def test_the_dictionary_holds_the_drop_count_channels_of_the_component_satisfying_013(
    fprime_graph, fprime_dictionary
):
    requirement = requirement_iri(fprime_graph, REQUIREMENT)
    (component,) = satisfying_elements(fprime_graph, requirement)
    graph = fprime_dictionary.graph
    channels = names(graph, ADAPTER.TelemetryChannel, ADAPTER.definedBy, component)
    assert {channel for channel in channels if channel.endswith("Dropped")} == DROP_COUNT_CHANNELS
    assert len(channels) == 6


@needs_checkout
def test_every_dictionary_entry_is_linked_to_the_part_named_by_its_component_instance(
    fprime_graph, fprime_dictionary
):
    graph = fprime_dictionary.graph
    assert fprime_dictionary.unresolved == []
    counts = {
        cls: len(set(graph.subjects(RDF.type, cls)))
        for cls in (ADAPTER.Command, ADAPTER.Event, ADAPTER.TelemetryChannel)
    }
    assert counts == {ADAPTER.Command: 3, ADAPTER.Event: 21, ADAPTER.TelemetryChannel: 11}
    for entry in graph.subjects(ADAPTER.name, None):
        (component,) = graph.objects(entry, ADAPTER.definedBy)
        instance = str(graph.value(entry, ADAPTER.name)).rpartition(".")[0]
        assert (component, RDF.type, SYSML.PartUsage) in fprime_graph
        assert fprime_graph.value(component, TOOLKIT_PROPERTY.declaredShortName) == Literal(
            instance
        )


@needs_checkout
def test_a_dictionary_entry_is_minted_as_the_target_of_its_key(
    fprime_dictionary, fprime_configuration
):
    name = "ComCcsds.comQueue.comIngressDropped"
    record = resolve_key(f"telemetry:{name}", fprime_configuration, "test")
    graph = fprime_dictionary.graph
    assert str(record) == (
        "https://example.org/weft/fprime-comccsds/dictionary/telemetry/"
        "ComCcsds%2EcomQueue%2EcomIngressDropped"
    )
    assert (record, ADAPTER.name, Literal(name)) in graph
    assert (record, ADAPTER.identifier, Literal(33554434)) in graph


def test_a_component_instance_that_names_no_part_or_several_is_reported(tmp_path):
    normative = model(
        one=("PartUsage", "Top.one"),
        twin1=("PartUsage", "Top.twin"),
        twin2=("PartUsage", "Top.twin"),
        definition=("PartDefinition", "Top.definition"),
    )
    path = write(
        tmp_path,
        "dictionary.csv",
        "kind,name,id\n"
        "command,Top.one.GO,1\n"
        "event,Top.missing.Lost,2\n"
        "telemetry,Top.twin.depth,3\n"
        "telemetry,Top.definition.depth,4\n",
    )
    source = read_dictionary(path, normative, CONFIGURATION)
    record = {
        name: resolve_key(f"{kind}:{name}", CONFIGURATION, "test")
        for kind, name in (
            ("command", "Top.one.GO"),
            ("event", "Top.missing.Lost"),
            ("telemetry", "Top.twin.depth"),
            ("telemetry", "Top.definition.depth"),
        )
    }
    assert source.unresolved == [
        UnresolvedKey(record["Top.missing.Lost"], "Top.missing", ()),
        UnresolvedKey(record["Top.twin.depth"], "Top.twin", (element("twin1"), element("twin2"))),
        UnresolvedKey(record["Top.definition.depth"], "Top.definition", ()),
    ]
    assert set(source.graph.subject_objects(ADAPTER.definedBy)) == {
        (record["Top.one.GO"], element("one"))
    }
    assert len(set(source.graph.subjects(ADAPTER.name, None))) == 4


@pytest.mark.parametrize(
    ("row", "message"),
    [
        ("parameter,Top.one.P,1", "has the kind 'parameter'"),
        ("command,GO,1", "names 'GO', which has no component instance"),
        ("command,Top.one.GO,0x10", "has the id '0x10', which is not an integer"),
        ("command,Top.one.GO", "has the id '', which is not an integer"),
        ("command,Top.one.GO,1\ncommand,Top.one.GO,2", "repeats the record"),
    ],
)
def test_a_malformed_dictionary_row_fails_naming_the_line(tmp_path, row, message):
    path = write(tmp_path, "dictionary.csv", f"kind,name,id\n{row}\n")
    with pytest.raises(AdapterError, match=message) as raised:
        read_dictionary(path, model(), CONFIGURATION)
    assert f"{path}:" in str(raised.value)


def test_a_table_without_a_column_fails_naming_it(tmp_path):
    path = write(tmp_path, "dictionary.csv", "kind,name\ncommand,Top.one.GO\n")
    with pytest.raises(AdapterError, match="the header has no column id"):
        read_dictionary(path, model(), CONFIGURATION)


def test_a_kind_without_a_base_names_the_setting(tmp_path):
    path = write(tmp_path, "dictionary.csv", "kind,name,id\ncommand,Top.one.GO,1\n")
    with pytest.raises(ConfigurationError, match='key-kind."command".base'):
        read_dictionary(path, model(), Configuration(BASE))


@needs_checkout
def test_five_tests_are_tagged_with_svc_comqueue_013(fprime_graph, fprime_inventory):
    requirement = requirement_iri(fprime_graph, REQUIREMENT)
    graph = fprime_inventory.graph
    assert names(graph, ADAPTER.Test, ADAPTER.taggedWith, requirement) == TAGGED_TESTS
    assert set(graph.objects(None, ADAPTER.taggedWith)) == {requirement}
    assert len(set(graph.subjects(RDF.type, ADAPTER.Test))) == 31
    assert fprime_inventory.unresolved == []


@needs_checkout
def test_a_test_has_the_iri_a_validated_by_key_for_it_resolves_to(
    fprime_inventory, fprime_results, fprime_configuration
):
    for test in TAGGED_TESTS:
        record = resolve_key(f"test:{test}", fprime_configuration, "test")
        assert (record, RDF.type, ADAPTER.Test) in fprime_inventory.graph
        assert (record, RDF.type, ADAPTER.Test) in fprime_results


def test_a_tag_that_names_no_requirement_or_several_is_reported(tmp_path):
    normative = model(
        usage=("RequirementUsage", "R-1"),
        concern=("ConcernUsage", "C-1"),
        part=("PartUsage", "P-1"),
        twin1=("RequirementUsage", "R-2"),
        twin2=("RequirementDefinition", "R-2"),
    )
    path = write(
        tmp_path,
        "tests.csv",
        "test,file,requirements\n"
        "Suite.one,a.cpp,R-1; C-1\n"
        "Suite.two,a.cpp,P-1;R-2;R-9\n"
        "Suite.three,a.cpp,\n"
        "Suite.four\n",
    )
    source = read_test_inventory(path, normative, CONFIGURATION)
    one, two, three, four = (
        resolve_key(f"test:Suite.{name}", CONFIGURATION, "test")
        for name in ("one", "two", "three", "four")
    )
    assert set(source.graph.subject_objects(ADAPTER.taggedWith)) == {
        (one, element("usage")),
        (one, element("concern")),
    }
    assert source.unresolved == [
        UnresolvedKey(two, "P-1", ()),
        UnresolvedKey(two, "R-2", (element("twin1"), element("twin2"))),
        UnresolvedKey(two, "R-9", ()),
    ]
    assert (three, RDF.type, ADAPTER.Test) in source.graph
    assert (four, RDF.type, ADAPTER.Test) in source.graph


@pytest.mark.parametrize(
    ("rows", "message"),
    [(",a.cpp,R-1", "names no test"), ("Suite.one,a.cpp,\nSuite.one,b.cpp,", "repeats the record")],
)
def test_a_malformed_inventory_row_fails_naming_the_line(tmp_path, rows, message):
    path = write(tmp_path, "tests.csv", f"test,file,requirements\n{rows}\n")
    with pytest.raises(AdapterError, match=message) as raised:
        read_test_inventory(path, model(), CONFIGURATION)
    assert f"{path}:" in str(raised.value)


@needs_checkout
def test_each_tagged_test_has_its_outcome_and_commit(fprime_results, fprime_configuration):
    commit = resolve_key(f"commit:{RESULTS_COMMIT}", fprime_configuration, "test")
    assert str(commit) == f"https://github.com/nasa/fprime/commit/{RESULTS_COMMIT}"
    assert (commit, RDF.type, ADAPTER.Commit) in fprime_results
    assert names(fprime_results, ADAPTER.Test) == TAGGED_TESTS
    for test in fprime_results.subjects(RDF.type, ADAPTER.Test):
        assert list(fprime_results.objects(test, ADAPTER.outcome)) == [Literal("passed")]
        assert list(fprime_results.objects(test, ADAPTER.ranAt)) == [commit]


REPORT = """<?xml version="1.0" encoding="UTF-8"?>
<testsuites>
  <testsuite name="pkg.test_mod">
    <testcase classname="pkg.test_mod" name="test_pass" />
    <testcase classname="pkg.test_mod" name="test_fail"><failure message="no" /></testcase>
    <testcase classname="pkg.test_mod" name="test_error"><error message="boom" /></testcase>
    <testcase classname="pkg.test_mod" name="test_skip"><skipped /></testcase>
    <testcase classname="pkg.test_mod" name="test_both"><failure /><error /></testcase>
    <testcase name="bare" />
  </testsuite>
</testsuites>
"""


def test_a_junit_report_gives_each_test_its_outcome(tmp_path):
    graph = read_test_results(write(tmp_path, "report.xml", REPORT), COMMIT, CONFIGURATION)
    outcomes = {
        str(graph.value(test, ADAPTER.name)): str(graph.value(test, ADAPTER.outcome))
        for test in graph.subjects(RDF.type, ADAPTER.Test)
    }
    assert outcomes == {
        "pkg.test_mod.test_pass": "passed",
        "pkg.test_mod.test_fail": "failed",
        "pkg.test_mod.test_error": "error",
        "pkg.test_mod.test_skip": "skipped",
        "pkg.test_mod.test_both": "error",
        "bare": "passed",
    }
    assert set(graph.objects(None, ADAPTER.ranAt)) == {URIRef(f"{BASE}commit/{COMMIT}")}


@pytest.mark.parametrize(
    ("report", "commit", "message"),
    [
        (REPORT, COMMIT[:7], "is not the full lowercase hash of a commit"),
        (REPORT, COMMIT.upper(), "is not the full lowercase hash of a commit"),
        ("<testsuites>", COMMIT, "no element found"),
        ('<testsuite><testcase classname="a" /></testsuite>', COMMIT, "a test case with no name"),
        (
            '<testsuites><testsuite><testcase classname="a" name="b" /></testsuite>'
            '<testsuite><testcase classname="a" name="b" /></testsuite></testsuites>',
            COMMIT,
            "repeats the record",
        ),
    ],
)
def test_a_malformed_report_or_commit_fails(tmp_path, report, commit, message):
    path = write(tmp_path, "report.xml", report)
    with pytest.raises(AdapterError, match=message):
        read_test_results(path, commit, CONFIGURATION)


def test_every_adapter_term_is_in_the_draft_namespace_and_labeled_draft():
    graph = adapter_vocabulary()
    assert dict(graph.namespaces())["adp"] == URIRef(str(ADAPTER))
    assert str(ADAPTER).startswith(vocabulary.NAMESPACE)
    terms = {term for term in graph.subjects(RDF.type, None) if isinstance(term, URIRef)}
    assert URIRef(str(ADAPTER)) in terms
    for term in terms:
        assert str(term).startswith(str(ADAPTER)), term
        assert (term, VOCABULARY_STATUS, Literal("draft")) in graph, term


@needs_checkout
def test_the_fprime_data_uses_every_adapter_term_and_each_property_with_its_range(
    fprime_dictionary, fprime_inventory, fprime_results
):
    declared = adapter_vocabulary()
    graphs = [fprime_dictionary.graph, fprime_inventory.graph, fprime_results]
    used = {
        term
        for graph in graphs
        for subject, predicate, value in graph
        for term in ((value,) if predicate == RDF.type else (predicate,))
    }
    classes = set(declared.subjects(RDF.type, OWL.Class))
    objects = set(declared.subjects(RDF.type, OWL.ObjectProperty))
    literals = set(declared.subjects(RDF.type, OWL.DatatypeProperty))
    assert used - {RDF.type} == classes | objects | literals
    for graph in graphs:
        for _, predicate, value in graph:
            if predicate in objects:
                assert isinstance(value, URIRef), (predicate, value)
            if predicate in literals:
                assert isinstance(value, Literal), (predicate, value)
                assert (value.datatype or STRING) == declared.value(predicate, RDFS.range)
