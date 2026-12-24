"""A version holon's interior held by reference: the backend, and what the commands write with it
and with a copy (docs/SPEC.md R6.1)."""

import json
import re
import shutil
from dataclasses import replace

import pytest
from holonic import HolonicDataset, RdflibBackend
from rdflib import RDF, XSD, BNode, Graph, Literal, URIRef
from rdflib.compare import isomorphic

from weft import holons, profile, runner
from weft.cli import main
from weft.configuration import CONFIGURATION_FILE, Configuration, ConfiguredIntent, RecordedRef
from weft.documentation import pages
from weft.holons import Version, build_holons, version_holon
from weft.intent import read_intent
from weft.projection import Projection
from weft.referenced_graphs import ReadOnlyGraphError, ReferencingBackend
from weft.report import as_data, compare, render_comparison, render_report, report
from weft.standard_library import VARIABLE
from weft.test._checkout import ROOT, needs_checkout
from weft.test._fprime import FPRIME_WITHHELD, SVC_COMQUEUE_013, clone, git
from weft.test._model import CORPUS

BASE = "https://example.org/pump/"
HELD = "urn:graph:held"
OWN = "urn:graph:own"
TASK = "verification-task"
SVC_COMCCSDS_003 = "https://example.org/weft/fprime-comccsds/requirement/SVC-COMCCSDS-003"
A, B, C = (URIRef(f"urn:node:{name}") for name in "abc")
P = URIRef("urn:property:p")
FRESH_IRI = re.compile(r"/holon/working/[0-9a-f]{32}$|^urn:prov:")


class CopyingBackend(RdflibBackend):
    """A backend that stores a copy where Weft's own holds a reference."""

    def reference_graph(self, graph_iri, graph):
        self.put_graph(graph_iri, graph)


def graph_of(*triples):
    graph = Graph()
    for triple in triples:
        graph.add(triple)
    return graph


def held_graph():
    return graph_of((A, P, B), (B, P, C), (A, RDF.type, C))


def filled(backend):
    """``backend`` with one graph under two names and one of its own that shares a triple."""
    graph = held_graph()
    backend.reference_graph(HELD, graph)
    backend.reference_graph(f"{HELD}/again", graph)
    backend.reference_graph(f"{HELD}/empty", Graph())
    backend.put_graph(OWN, graph_of((A, P, B), (C, P, A)))
    return backend


QUERIES = [
    "SELECT ?g ?s ?p ?o WHERE { GRAPH ?g { ?s ?p ?o } }",
    "SELECT ?g ?o WHERE { GRAPH ?g { <urn:node:a> <urn:property:p>/<urn:property:p> ?o } }",
    "SELECT ?s ?p ?o WHERE { ?s ?p ?o }",
    "SELECT ?s WHERE { ?s <urn:property:p> <urn:node:b> }",
    "SELECT (COUNT(*) AS ?n) WHERE { ?s ?p ?o }",
    "SELECT ?g (COUNT(*) AS ?n) WHERE { GRAPH ?g { ?s ?p ?o } } GROUP BY ?g",
    f"SELECT ?s ?o WHERE {{ GRAPH <{HELD}> {{ ?s <urn:property:p> ?o }} }}",
    "SELECT ?s ?o WHERE { ?s <urn:property:p>+ ?o }",
    f"SELECT ?s WHERE {{ GRAPH <{OWN}> {{ ?s ?p ?o }} FILTER NOT EXISTS "
    f"{{ GRAPH <{HELD}> {{ ?s ?p ?o }} }} }}",
]


def rows(backend, query):
    return sorted(sorted(row.items()) for row in backend.query(query))


@pytest.mark.parametrize("query", QUERIES)
def test_a_query_reads_a_referenced_graph_as_it_reads_a_copy(query):
    found = rows(filled(ReferencingBackend()), query)
    assert found
    assert found == rows(filled(CopyingBackend()), query)


def test_the_store_methods_read_a_referenced_graph_as_they_read_a_copy():
    referenced, copied = filled(ReferencingBackend()), filled(CopyingBackend())
    assert referenced.read_only_graphs() == {HELD, f"{HELD}/again", f"{HELD}/empty"}
    assert sorted(referenced.list_named_graphs()) == sorted(copied.list_named_graphs())
    assert len(referenced.ds) == len(copied.ds)
    for name in (HELD, f"{HELD}/again", f"{HELD}/empty", OWN, "urn:graph:absent"):
        assert referenced.graph_exists(name) == copied.graph_exists(name)
        assert set(referenced.get_graph(name)) == set(copied.get_graph(name))
    for triple in ((A, P, B), (C, P, A), (B, P, C), (C, P, C)):
        contexts = [
            {str(context.identifier) for context in backend.ds.store.contexts(triple)}
            for backend in (referenced, copied)
        ]
        assert contexts[0] == contexts[1]


def test_each_quad_of_a_graph_is_read_as_from_a_copy():
    found = [
        sorted(
            (*map(str, quad), name)
            for name in (HELD, f"{HELD}/again", OWN)
            for quad in backend.ds.quads((None, None, None, URIRef(name)))
        )
        for backend in (filled(ReferencingBackend()), filled(CopyingBackend()))
    ]
    assert found[0] == found[1]
    assert len(found[0]) == 18


def test_a_referenced_graph_is_the_callers_graph_and_not_a_copy():
    backend, graph = ReferencingBackend(), held_graph()
    backend.reference_graph(HELD, graph)
    graph.add((C, P, C))
    assert (C, P, C) in backend.get_graph(HELD)
    backend.get_graph(HELD).add((C, P, B))
    assert (C, P, B) not in graph


WRITES = {
    "put_graph": lambda backend: backend.put_graph(HELD, Graph()),
    "post_graph": lambda backend: backend.post_graph(HELD, Graph()),
    "parse_into": lambda backend: backend.parse_into(HELD, ""),
    "insert": lambda backend: backend.update(
        f"INSERT DATA {{ GRAPH <{HELD}> {{ <a:a> a <a:b> }} }}"
    ),
    "delete": lambda backend: backend.update(
        "DELETE { GRAPH ?g { ?s ?p ?o } } WHERE { GRAPH ?g { ?s ?p ?o } }"
    ),
    "clear": lambda backend: backend.update(f"CLEAR GRAPH <{HELD}>"),
    "graph": lambda backend: backend.ds.graph(URIRef(HELD)).add((C, P, C)),
    "union": lambda backend: backend.ds.store.remove((A, P, B), None),
}


@pytest.mark.parametrize("write", WRITES)
def test_a_write_to_a_referenced_graph_is_refused(write):
    backend, graph = ReferencingBackend(), held_graph()
    backend.reference_graph(HELD, graph)
    with pytest.raises(ReadOnlyGraphError, match=HELD):
        WRITES[write](backend)
    assert set(graph) == set(held_graph())


@pytest.mark.parametrize(
    "update",
    [f"CLEAR SILENT GRAPH <{HELD}>", f"COPY SILENT <{OWN}> TO <{HELD}>"],
)
def test_a_silent_update_of_a_referenced_graph_is_ignored(update):
    backend, graph = ReferencingBackend(), held_graph()
    backend.reference_graph(HELD, graph)
    backend.put_graph(OWN, graph_of((C, P, C)))
    backend.update(update)
    assert set(graph) == set(backend.get_graph(HELD)) == set(held_graph())


def test_a_file_is_not_loaded_into_a_referenced_graph(tmp_path):
    backend, graph = ReferencingBackend(), held_graph()
    backend.reference_graph(HELD, graph)
    file = tmp_path / "one.nt"
    file.write_text("<urn:node:c> <urn:property:p> <urn:node:c> .\n", encoding="utf-8")
    with pytest.raises(Exception, match="Could not load"):
        backend.update(f"LOAD <{file.as_uri()}> INTO GRAPH <{HELD}>")
    backend.update(f"LOAD SILENT <{file.as_uri()}> INTO GRAPH <{HELD}>")
    assert set(graph) == set(held_graph())


def test_an_update_refused_at_a_referenced_graph_keeps_what_it_wrote_before():
    backend, graph = ReferencingBackend(), held_graph()
    backend.reference_graph(HELD, graph)
    with pytest.raises(ReadOnlyGraphError, match=HELD):
        backend.update(
            f"INSERT DATA {{ GRAPH <{OWN}> {{ <{C}> <{P}> <{C}> }} }} ; "
            f"INSERT DATA {{ GRAPH <{HELD}> {{ <{C}> <{P}> <{C}> }} }}"
        )
    assert set(backend.get_graph(OWN)) == {(C, P, C)}
    assert set(graph) == set(held_graph())


REMOVALS = {
    "delete_graph": lambda backend: backend.delete_graph(HELD),
    "drop": lambda backend: backend.update(f"DROP GRAPH <{HELD}>"),
}


@pytest.mark.parametrize("removal", REMOVALS)
def test_removing_a_referenced_graph_drops_the_reference_and_keeps_the_graph(removal):
    backend, graph = ReferencingBackend(), held_graph()
    backend.reference_graph(HELD, graph)
    REMOVALS[removal](backend)
    assert set(graph) == set(held_graph())
    assert not backend.graph_exists(HELD)
    assert backend.read_only_graphs() == frozenset()
    backend.put_graph(HELD, graph_of((C, P, C)))
    assert set(backend.get_graph(HELD)) == {(C, P, C)}


def test_a_graph_iri_the_dataset_already_holds_is_not_referenced():
    backend, graph = ReferencingBackend(), held_graph()
    backend.put_graph(OWN, held_graph())
    with pytest.raises(ValueError, match="already held"):
        backend.reference_graph(OWN, graph)
    backend.reference_graph(HELD, graph)
    backend.reference_graph(HELD, graph)
    with pytest.raises(ValueError, match="already held"):
        backend.reference_graph(HELD, held_graph())
    with pytest.raises(ValueError, match="the same dataset"):
        backend.reference_graph("urn:graph:other", backend.ds.graph(URIRef(OWN)))
    assert backend.read_only_graphs() == {HELD}


def interiors(configuration, versions):
    base = configuration.project_base()
    return {f"{version_holon(base, version.ref)}/interior" for version in versions}


def test_versions_that_share_a_normative_graph_hold_it_read_only():
    shared = held_graph()
    refs = RecordedRef("branch", "main", None, True), RecordedRef("tag", "v1", "a" * 40)
    configuration = Configuration(BASE, repository="https://example.org/pump.git", refs=refs)
    versions = [
        Version(ref, "a" * 40, shared, Projection(Graph(), Graph(), []), configuration, "a" * 40)
        for ref in refs
    ]
    dataset = build_holons(configuration, versions, [])
    main_holon, tag_holon = (version_holon(BASE, ref) for ref in refs)
    assert isinstance(dataset.backend, ReferencingBackend)
    assert dataset.backend.read_only_graphs() == interiors(configuration, versions)
    with pytest.raises(ReadOnlyGraphError, match=main_holon):
        dataset.add_interior(main_holon, "<a:a> a <a:b> .", graph_iri=f"{main_holon}/interior")
    with pytest.raises(ReadOnlyGraphError, match=main_holon):
        dataset.backend.put_graph(f"{main_holon}/interior", Graph())
    dataset.remove_holon(main_holon)
    assert dataset.get_holon(main_holon) is None
    assert set(shared) == set(held_graph())
    assert set(dataset.backend.get_graph(f"{tag_holon}/interior")) == set(held_graph())


def test_a_membrane_validates_a_referenced_interior_as_it_validates_a_copy():
    shapes = (
        "@prefix sh: <http://www.w3.org/ns/shacl#> . <urn:shape:s> a sh:NodeShape ; "
        "sh:targetNode <urn:node:a>, <urn:node:c> ; "
        "sh:property [ sh:path <urn:property:p> ; sh:minCount 1 ] ."
    )
    reports = []
    for backend in (ReferencingBackend(), CopyingBackend()):
        dataset = HolonicDataset(backend)
        dataset.add_holon("urn:holon:h", "h")
        backend.reference_graph("urn:holon:h/interior", held_graph())
        dataset.register_layer("urn:holon:h", "urn:holon:h/interior", "interior")
        dataset.add_boundary("urn:holon:h", shapes)
        reports.append(dataset.validate_membrane("urn:holon:h"))
    referenced, copied = reports
    assert [violation.focus_node for violation in referenced.shape_violations] == [str(C)]
    assert referenced.health == copied.health
    assert [v.focus_node for v in copied.shape_violations] == [str(C)]


def without_fresh_terms(provenance):
    """``provenance`` with each IRI a run mints as a blank node and each time as one literal."""

    def replaced(term):
        if isinstance(term, URIRef) and FRESH_IRI.search(term):
            return BNode(str(term))
        if isinstance(term, Literal) and term.datatype == XSD.dateTime:
            return Literal("time")
        return term

    return graph_of(*(tuple(map(replaced, triple)) for triple in provenance))


def assert_same_run(one, other):
    assert isomorphic(without_fresh_terms(one.provenance), without_fresh_terms(other.provenance))
    assert (one.content is None) == (other.content is None)
    if one.content is not None:
        assert isomorphic(one.content, other.content)
    assert one.findings == other.findings
    assert one.denial == other.denial
    assert (one.report is None) == (other.report is None)
    if one.report is not None:
        assert one.report.health == other.report.health
        assert one.report.conforms == other.report.conforms
        assert sorted(one.report.infos) == sorted(other.report.infos)


def built_both_ways(configuration, versions, sources):
    """The holons with each interior by reference, and with each interior copied."""
    policy = profile.shapes()
    referenced = build_holons(configuration, versions, sources, policy)
    with pytest.MonkeyPatch.context() as patched:
        patched.setattr(holons, "ReferencingBackend", CopyingBackend)
        copied = build_holons(configuration, versions, sources, policy)
    assert isinstance(referenced.backend, ReferencingBackend)
    assert referenced.backend.read_only_graphs() == interiors(configuration, versions)
    assert not isinstance(copied.backend, ReferencingBackend)
    return referenced, copied


@pytest.fixture(scope="module")
def fprime_datasets(fprime_inputs):
    return built_both_ways(*fprime_inputs)


FPRIME_RUNS = [
    ("fprime-capture", SVC_COMQUEUE_013),
    (FPRIME_WITHHELD, SVC_COMQUEUE_013),
    ("main", SVC_COMCCSDS_003),
]


@needs_checkout
def test_the_fprime_holons_hold_the_same_graphs_by_reference_as_with_a_copy(
    fprime_inputs, fprime_datasets
):
    configuration, _, _ = fprime_inputs
    referenced, copied = fprime_datasets
    names = {context.identifier for context in copied.backend.ds.store.contexts()}
    assert {context.identifier for context in referenced.backend.ds.store.contexts()} == names
    for name in names:
        one, other = (dataset.backend.ds.graph(name) for dataset in fprime_datasets)
        if str(name) == copied.registry_iri:
            one, other = without_fresh_terms(one), without_fresh_terms(other)
        assert set(one) == set(other), name
    every_graph = (
        "SELECT ?g ?type (COUNT(*) AS ?n) WHERE "
        f"{{ GRAPH ?g {{ <{SVC_COMQUEUE_013}> a ?type ; ?p ?o }} }} GROUP BY ?g ?type"
    )
    found = rows(referenced.backend, every_graph)
    assert found == rows(copied.backend, every_graph)
    withheld, capture = (
        f"{configuration.project_base()}holon/tag/{tag}/interior"
        for tag in (FPRIME_WITHHELD, "fprime-capture")
    )
    assert {withheld, capture} <= {dict(row)["g"] for row in found}


@needs_checkout
def test_the_fprime_runs_are_the_same_by_reference_as_with_a_copy(fprime_inputs, fprime_datasets):
    configuration, _, _ = fprime_inputs
    outcomes = []
    for ref, focus in FPRIME_RUNS:
        one, other = (
            runner.run_intent(dataset, configuration, read_intent(TASK), ref, focus, "agent-1")
            for dataset in fprime_datasets
        )
        assert_same_run(one, other)
        outcomes.append(one.content is not None)
    assert outcomes == [True, False, False]


@needs_checkout
def test_a_denied_fprime_run_is_the_same_by_reference_as_with_a_copy(fprime_inputs):
    configuration, versions, sources = fprime_inputs
    closing = replace(configuration, intents=(ConfiguredIntent(TASK, ("dictionary-fa2fe56",)),))
    one, other = (
        runner.run_intent(
            dataset, closing, read_intent(TASK), "fprime-capture", SVC_COMQUEUE_013, "agent-1"
        )
        for dataset in built_both_ways(closing, versions, sources)
    )
    assert one.denial is not None
    assert_same_run(one, other)


@needs_checkout
def test_the_fprime_reports_and_pages_are_the_same_by_reference_as_with_a_copy(
    fprime_inputs, fprime_datasets
):
    configuration, versions, _ = fprime_inputs
    base, keys = configuration.project_base(), configuration.key_bases
    written = []
    for dataset in fprime_datasets:
        reports = {
            version.ref.name: report(dataset, base, version.ref, keys) for version in versions
        }
        comparison = compare(reports[FPRIME_WITHHELD], reports["fprime-capture"])
        written.append(
            [
                {name: render_report(found, keys) for name, found in reports.items()},
                json.dumps({name: as_data(found) for name, found in reports.items()}),
                render_comparison(comparison, keys),
                [pages(reports[version.ref.name], version, {}, keys) for version in versions],
            ]
        )
    assert written[0] == written[1]


@pytest.fixture(scope="module")
def corpus_project(tmp_path_factory):
    """A clone of this checkout whose working tree is the corpus model, with a tag recorded
    beside ``main`` at the same commit."""
    checkout = clone(tmp_path_factory.mktemp("corpus"))
    git(checkout, "checkout", "-q", "main", "--", CORPUS.relative_to(ROOT).as_posix())
    git(checkout, "tag", "-f", "corpus-same", "main")
    directory = checkout / CORPUS.relative_to(ROOT)
    with (directory / CONFIGURATION_FILE).open("a", encoding="utf-8") as file:
        file.write(f'\n[tag.corpus-same]\ncommit = "{git(checkout, "rev-parse", "main")}"\n')
    return directory


CORPUS_COMMANDS = [
    ["intent", "run", "issue-status", "main", "--focus", "SYS-001"],
    ["intent", "run", "issue-status", "corpus-same", "--focus", "SYS-001"],
    ["report", "corpus-same"],
    ["report", "main", "--json"],
    ["report", "main", "--compare", "corpus-same"],
    ["docs", "main", "--output"],
]


def normalized(output):
    """``output`` with the provenance of a run, if it holds one, as a graph of its own."""
    if not output.startswith("{") or "provenance" not in (data := json.loads(output)):
        return output, Graph()
    provenance = Graph().parse(data=data.pop("provenance"), format="turtle")
    return data, without_fresh_terms(provenance)


@needs_checkout
@pytest.mark.parametrize("command", CORPUS_COMMANDS, ids=" ".join)
def test_a_command_on_the_corpus_writes_the_same_by_reference_as_with_a_copy(
    corpus_project, library, monkeypatch, capsys, tmp_path, command
):
    monkeypatch.setenv(VARIABLE, str(library))
    monkeypatch.chdir(corpus_project)
    built = []

    def recorded(*arguments, **keywords):
        built.append(build_holons(*arguments, **keywords))
        return built[-1]

    monkeypatch.setattr(holons, "build_holons", recorded)
    monkeypatch.setattr(runner, "build_holons", recorded)
    results, provenances = [], []
    for backend in (ReferencingBackend, CopyingBackend):
        monkeypatch.setattr(holons, "ReferencingBackend", backend)
        output = tmp_path / "pages"
        status = main([*command, str(output)] if command[-1] == "--output" else command)
        written = capsys.readouterr()
        files = {
            path.relative_to(output).as_posix(): path.read_bytes()
            for path in sorted(output.rglob("*"))
            if path.is_file()
        }
        shutil.rmtree(output, ignore_errors=True)
        printed, provenance = normalized(written.out)
        results.append((status, written.err, files, printed))
        provenances.append(provenance)
    assert results[0] == results[1]
    assert isomorphic(*provenances)
    referenced, _ = built
    assert isinstance(referenced.backend, ReferencingBackend)
    assert len(referenced.backend.read_only_graphs()) == 2
