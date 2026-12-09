"""The intents Weft ships and the runner that runs them (decision 0010, Intents)."""

import re
import shutil

import pytest
from holonic import SealedPortalError
from rdflib import RDF, RDFS, Graph, Literal, Namespace, URIRef
from rdflib.plugins.sparql import prepareQuery

from weft import intent
from weft.configuration import Configuration, ConfiguredIntent, ConfiguredSource, RecordedRef
from weft.holons import Source, Version, build_holons, model_holon, source_holon, template
from weft.intent import (
    INTENTS,
    QUERIES,
    SH,
    IntentError,
    comment_lines,
    property_path,
    read_intent,
    shape_graph,
    shipped_definitions,
    shipped_intents,
)
from weft.projection import Projection
from weft.runner import Denial, run_intent
from weft.test._fprime import DROP_COUNT_CHANNELS, SVC_COMQUEUE_013
from weft.vocabulary import DICTIONARY, MODEL, PROJECTION, TEST

PROV = Namespace("http://www.w3.org/ns/prov#")
CGA = Namespace("urn:holonic:ontology:")
BASE = "https://example.org/pump/"
TASK = "verification-task"
AGENT = "agent-1"
REQUIREMENT = URIRef(f"{BASE}requirement/P-1")
COMPONENT = URIRef(f"{BASE}element/pump")
CLAIM = URIRef(f"{BASE}satisfy/P-1")
ENTRY = URIRef(f"{BASE}dictionary/pump.flow")
TESTED = URIRef(f"{BASE}test/flow")
MAIN = RecordedRef("branch", "main", None, True)
V1 = RecordedRef("tag", "v1", "b" * 40)
DICTIONARY_SOURCE = ConfiguredSource("dictionary", "dictionary", "dictionary.csv", "main")
TESTS_SOURCE = ConfiguredSource("tests", "test-inventory", "tests.csv", "main")


def projection():
    graph, report = Graph(), Graph()
    graph.add((REQUIREMENT, RDF.type, PROJECTION.Requirement))
    graph.add((REQUIREMENT, PROJECTION.shortName, Literal("P-1")))
    graph.add((CLAIM, RDF.type, PROJECTION.SatisfyClaim))
    graph.add((CLAIM, PROJECTION.requirement, REQUIREMENT))
    graph.add((CLAIM, PROJECTION.satisfiedBy, COMPONENT))
    graph.add((COMPONENT, RDF.type, PROJECTION.Component))
    graph.add((COMPONENT, PROJECTION.shortName, Literal("pump")))
    report.add((REQUIREMENT, PROJECTION.verificationMethod, PROJECTION.test))
    return Projection(graph, report, [])


def dictionary():
    graph = Graph()
    graph.add((ENTRY, RDF.type, DICTIONARY.TelemetryChannel))
    graph.add((ENTRY, DICTIONARY.name, Literal("pump.flow")))
    graph.add((ENTRY, DICTIONARY.definedBy, COMPONENT))
    return graph


def inventory():
    graph = Graph()
    graph.add((TESTED, RDF.type, TEST.Test))
    graph.add((TESTED, TEST.name, Literal("flow")))
    graph.add((TESTED, TEST.taggedWith, REQUIREMENT))
    return graph


def pump_project(closed=(), intents=(TASK,)):
    """A project offering ``intents``, whose ``main`` holds a requirement its component
    satisfies, with a dictionary and a test inventory paired with ``main``, and an empty
    tag ``v1``."""
    configuration = Configuration(
        BASE,
        repository="https://example.org/pump.git",
        refs=(MAIN, V1),
        sources=(DICTIONARY_SOURCE, TESTS_SOURCE),
        intents=tuple(ConfiguredIntent(name, tuple(closed)) for name in intents),
    )
    empty = Projection(Graph(), Graph(), [])
    versions = [
        Version(MAIN, "a" * 40, Graph(), projection(), configuration, None),
        Version(V1, "b" * 40, Graph(), empty, configuration, None),
    ]
    sources = [
        Source(DICTIONARY_SOURCE, dictionary(), "c" * 40, MAIN),
        Source(TESTS_SOURCE, inventory(), "d" * 40, MAIN),
    ]
    return configuration, build_holons(configuration, versions, sources)


def registry(dataset):
    return dataset.backend.get_graph(dataset.registry_iri)


def described(dataset):
    """The registry's triples, without holonic's inventory of the registry itself."""
    return {
        triple
        for triple in registry(dataset)
        if not str(triple[0]).startswith(dataset.registry_iri)
    }


REFRESHED = (CGA.tripleCount, CGA.lastModified, CGA.refreshedAt)


def refreshed(registry_iri, triple):
    """Whether holonic's refresh of the registry rewrites ``triple``: its inventory
    records and the registry's own counts and timestamps."""
    subject, predicate, _ = triple
    return str(subject).startswith(f"{registry_iri}/inventory/") or (
        str(subject) == registry_iri and predicate in REFRESHED
    )


def store(dataset):
    """Every named graph's triples, by graph, without the triples holonic's refresh of
    the registry rewrites."""
    graphs = {}
    for name in dataset.backend.list_named_graphs():
        triples = set(dataset.backend.get_graph(name))
        if name == dataset.registry_iri:
            triples = {triple for triple in triples if not refreshed(name, triple)}
        graphs[name] = triples
    return graphs


def holons_of(dataset):
    return {holon.iri for holon in dataset.list_holons()}


def associated(record, agent):
    """The activities of ``record`` associated with ``agent``, directly or through a
    qualified association."""
    query = """
        SELECT ?activity WHERE {
          ?activity a prov:Activity .
          { ?activity prov:wasAssociatedWith ?agent }
          UNION { ?activity prov:qualifiedAssociation/prov:agent ?agent }
        }"""
    return {
        row.activity
        for row in record.query(query, initNs={"prov": PROV}, initBindings={"agent": agent})
    }


def test_a_runs_provenance_names_its_agent_and_the_commit_the_ref_resolved_to():
    configuration, dataset = pump_project()
    run = run_intent(dataset, configuration, read_intent(TASK), "main", str(REQUIREMENT), AGENT)
    assert run.agent == f"{BASE}agent/{AGENT}"
    assert run.commit == "a" * 40
    agent = URIRef(run.agent)
    assert len(associated(run.provenance, agent)) == 4
    version = URIRef(f"{BASE}holon/branch/main")
    assert run.provenance.value(version, MODEL.commit) == Literal(run.commit)
    assert run.provenance.value(version, MODEL.refName) == Literal("refs/heads/main")
    plans = set(run.provenance.objects(None, PROV.hadPlan))
    assert plans == {
        URIRef(template(BASE, TASK, kind, name))
        for kind, name in (("branch", "main"), ("source", "dictionary"), ("source", "tests"))
    }
    assert run.provenance.value(URIRef(source_holon(BASE, "tests")), MODEL.sourceCommit) == (
        Literal("d" * 40)
    )


def test_a_completed_run_leaves_no_working_holon_and_the_same_portals_and_templates():
    configuration, dataset = pump_project()
    before = described(dataset)
    holons, portals = holons_of(dataset), dataset.list_portals()
    templates = dataset.find_portal_templates()
    definition = read_intent(TASK)
    shapes = len(definition.shapes)
    run = run_intent(dataset, configuration, definition, "main", str(REQUIREMENT), AGENT)
    assert run.content is not None
    assert holons_of(dataset) == holons
    assert dataset.list_portals() == portals
    assert dataset.find_portal_templates() == templates
    assert described(dataset) == before
    assert len(definition.shapes) == shapes
    assert (definition.focus, SH.targetNode, None) not in definition.shapes


def test_a_conforming_run_returns_what_the_shape_reaches_from_the_focus():
    configuration, dataset = pump_project()
    run = run_intent(dataset, configuration, read_intent(TASK), "main", str(REQUIREMENT), AGENT)
    assert run.report is not None and run.report.conforms
    assert run.findings == []
    assert run.content is not None
    assert (ENTRY, DICTIONARY.definedBy, COMPONENT) in run.content
    assert (TESTED, TEST.taggedWith, REQUIREMENT) in run.content
    assert (REQUIREMENT, PROJECTION.verificationMethod, PROJECTION.test) in run.content


def test_a_run_with_a_violation_returns_no_content_and_names_each_missing_path():
    configuration, dataset = pump_project()
    before = store(dataset)
    run = run_intent(dataset, configuration, read_intent(TASK), "v1", str(REQUIREMENT), AGENT)
    assert run.content is None
    assert run.commit == "b" * 40
    violated = {finding.path for finding in run.findings if finding.severity == "Violation"}
    assert f"<{RDF.type}>" in violated
    assert f"^<{PROJECTION.requirement}>/<{PROJECTION.satisfiedBy}>/^<{DICTIONARY.definedBy}>" in (
        violated
    )
    assert {finding.focus for finding in run.findings} == {str(REQUIREMENT)}
    assert store(dataset) == before


def test_a_closed_input_ends_the_run_with_a_denial_and_no_content():
    configuration, dataset = pump_project(closed=("dictionary",))
    before = store(dataset)
    run = run_intent(dataset, configuration, read_intent(TASK), "main", str(REQUIREMENT), AGENT)
    assert run.denial == Denial(
        template(BASE, TASK, "source", "dictionary"), source_holon(BASE, "dictionary")
    )
    assert run.content is None
    assert run.report is None
    assert store(dataset) == before


def test_a_run_stops_at_the_first_closed_input_and_traverses_no_other():
    configuration, dataset = pump_project(closed=("dictionary", "tests"))
    run = run_intent(dataset, configuration, read_intent(TASK), "main", str(REQUIREMENT), AGENT)
    assert run.denial is not None
    assert run.denial.template == template(BASE, TASK, "source", "dictionary")
    configuration, dataset = pump_project(closed=("dictionary",))
    run = run_intent(dataset, configuration, read_intent(TASK), "main", str(REQUIREMENT), AGENT)
    assert set(run.provenance.objects(None, PROV.hadPlan)) == {
        URIRef(template(BASE, TASK, "branch", "main"))
    }


def test_a_template_sealed_by_its_type_is_raised_not_reported_as_a_closed_input():
    configuration, dataset = pump_project()
    sealed = URIRef(template(BASE, TASK, "source", "dictionary"))
    boundary = f"{model_holon(BASE)}/boundary"
    dataset.backend.update(
        f"INSERT DATA {{ GRAPH <{boundary}> {{ <{sealed}> a <{CGA.SealedPortal}> }} }}"
    )
    before = store(dataset)
    with pytest.raises(SealedPortalError) as refused:
        run_intent(dataset, configuration, read_intent(TASK), "main", str(REQUIREMENT), AGENT)
    assert not refused.value.declared_not_traversable
    assert store(dataset) == before


def failing_on(calls):
    """A replacement that raises on its ``calls``-th call and delegates the others."""

    def replace(method):
        count = 0

        def wrapper(*arguments, **keywords):
            nonlocal count
            count += 1
            if count == calls:
                raise RuntimeError("injected")
            return method(*arguments, **keywords)

        return wrapper

    return replace


@pytest.mark.parametrize(
    ("method", "calls"),
    [
        ("add_holon", 2),
        ("traverse_template", 1),
        ("traverse_template", 2),
        ("validate_membrane", 1),
        ("record_validation", 1),
    ],
)
def test_a_run_that_raises_leaves_the_store_as_it_was(monkeypatch, method, calls):
    configuration, dataset = pump_project()
    before = store(dataset)
    monkeypatch.setattr(dataset, method, failing_on(calls)(getattr(dataset, method)))
    with pytest.raises(RuntimeError, match="injected"):
        run_intent(dataset, configuration, read_intent(TASK), "main", str(REQUIREMENT), AGENT)
    assert store(dataset) == before


@pytest.mark.parametrize(
    ("ref", "message"),
    [("feature", "names 0 recorded refs"), ("refs/tags/v2", "names 0 recorded refs")],
)
def test_a_run_on_a_ref_the_project_does_not_record_is_refused(ref, message):
    configuration, dataset = pump_project()
    with pytest.raises(ValueError, match=message):
        run_intent(dataset, configuration, read_intent(TASK), ref, str(REQUIREMENT), AGENT)


def test_a_run_of_an_intent_the_model_does_not_offer_is_refused():
    configuration, dataset = pump_project(intents=())
    with pytest.raises(ValueError, match="does not offer the intent 'verification-task'"):
        run_intent(dataset, configuration, read_intent(TASK), "main", str(REQUIREMENT), AGENT)


@pytest.fixture(scope="module")
def fprime_task(fprime_holons):
    configuration, _, dataset, _ = fprime_holons
    return run_intent(
        dataset, configuration, read_intent(TASK), "fprime-capture", SVC_COMQUEUE_013, AGENT
    )


def test_the_verification_task_for_svc_comqueue_013_conforms_and_holds_the_drop_counts(
    fprime_task,
):
    assert fprime_task.report is not None and fprime_task.report.conforms
    assert fprime_task.findings == []
    assert fprime_task.content is not None
    channels = {
        str(fprime_task.content.value(entry, DICTIONARY.name))
        for entry in fprime_task.content.subjects(RDF.type, DICTIONARY.TelemetryChannel)
    }
    assert DROP_COUNT_CHANNELS <= channels
    assert (URIRef(SVC_COMQUEUE_013), PROJECTION.verificationMethod, PROJECTION.test) in (
        fprime_task.content
    )


def test_the_verification_task_without_the_dictionary_names_the_missing_property(fprime_inputs):
    configuration, versions, sources = fprime_inputs
    dataset = build_holons(configuration, versions, sources)
    dataset.remove_holon(source_holon(configuration.project_base(), "dictionary-fa2fe56"))
    run = run_intent(
        dataset, configuration, read_intent(TASK), "fprime-capture", SVC_COMQUEUE_013, AGENT
    )
    assert run.content is None
    (violation,) = [finding for finding in run.findings if finding.severity == "Violation"]
    assert violation.path is not None and violation.path.endswith(f"^<{DICTIONARY.definedBy}>")
    assert violation.message == "The satisfying component defines no dictionary entry."


FIXTURE_RUNS = {
    TASK: (
        test_the_verification_task_for_svc_comqueue_013_conforms_and_holds_the_drop_counts,
        test_the_verification_task_without_the_dictionary_names_the_missing_property,
    ),
}


def test_every_intent_weft_ships_has_a_fixture_run_on_a_model_in_this_repository():
    assert set(shipped_intents()) == set(FIXTURE_RUNS)
    assert all(run.__name__ in globals() for runs in FIXTURE_RUNS.values() for run in runs)


def constructed(query):
    """The triple patterns of a CONSTRUCT query's template."""
    return list(prepareQuery(query).algebra.template)


def violation_paths(definition):
    """The path of every property shape of the shape graph at Violation severity."""
    for shape in set(definition.shapes.subjects(SH.path, None)):
        severity = definition.shapes.value(shape, SH.severity, default=SH.Violation)
        if severity == SH.Violation:
            yield property_path(definition.shapes, shape)


def test_every_property_an_intent_requires_at_violation_severity_is_one_its_queries_produce():
    for definition in shipped_definitions().values():
        queries = [definition.version_query, *definition.source_queries.values()]
        produced = {predicate for query in queries for _, predicate, _ in constructed(query)}
        for path in violation_paths(definition):
            assert {step.predicate for step in path.steps} <= produced, path.sparql()


def test_the_satisfy_claim_query_exists_once_and_every_intent_reads_its_queries_from_one_place():
    claims = [
        path.name
        for path in sorted(QUERIES.glob("*.rq"))
        if any(
            (predicate, value) == (RDF.type, PROJECTION.SatisfyClaim)
            for _, predicate, value in constructed(path.read_text(encoding="utf-8"))
        )
    ]
    assert claims == ["requirement.rq"]
    used = {
        file
        for definition in shipped_definitions().values()
        for file in definition.query_files.values()
    }
    assert used <= {path.name for path in QUERIES.glob("*.rq")}


def test_a_comment_or_a_hash_outside_a_declarations_iri_is_reported():
    query = "\n".join(
        [
            "PREFIX d: <https://x/v#>",
            "base <https://x/b#>",
            "PREFIX e: <https://x/e#> # trailing",
            "CONSTRUCT {  # note",
            '?s d:p "#a" }',
            "WHERE { ?s <p> ?o FILTER(?o<1)#note>",
            "}",
        ]
    )
    assert comment_lines(query) == [
        "PREFIX e: <https://x/e#> # trailing",
        "CONSTRUCT {  # note",
        '?s d:p "#a" }',
        "WHERE { ?s <p> ?o FILTER(?o<1)#note>",
    ]


def test_the_queries_emitted_as_template_triples_hold_no_comment():
    for path in QUERIES.glob("*.rq"):
        assert comment_lines(path.read_text(encoding="utf-8")) == [], path.name


def test_a_query_file_with_a_comment_is_refused(tmp_path, monkeypatch):
    queries = tmp_path / "queries"
    shutil.copytree(QUERIES, queries)
    path = queries / "dictionary.rq"
    path.write_text(
        path.read_text(encoding="utf-8").replace("CONSTRUCT {", "CONSTRUCT {  # note"),
        encoding="utf-8",
    )
    monkeypatch.setattr(intent, "QUERIES", queries)
    with pytest.raises(
        IntentError, match=r"dictionary\.rq, which holds a # outside the IRI of a PREFIX"
    ):
        read_intent(TASK)


def test_an_intents_shapes_are_minted_under_its_shape_graph():
    for name, definition in shipped_definitions().items():
        minted = {
            str(subject)
            for subject in definition.shapes.subjects()
            if isinstance(subject, URIRef) and subject != URIRef(shape_graph(name))
        }
        assert minted
        assert all(subject.startswith(f"{shape_graph(name)}#") for subject in minted)
        assert definition.iri == f"https://example.org/weft/intent/{name}"


def copied_intent(tmp_path, change=None, shapes=None):
    directory = tmp_path / TASK
    shutil.copytree(INTENTS / TASK, directory)
    if change is not None:
        path = directory / "intent.toml"
        path.write_text(change(path.read_text(encoding="utf-8")), encoding="utf-8")
    if shapes is not None:
        path = directory / "shape.ttl"
        path.write_text(path.read_text(encoding="utf-8") + shapes, encoding="utf-8")
    return directory


PREFIXES = (
    "@prefix sh: <http://www.w3.org/ns/shacl#> .\n"
    "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .\n"
    "@prefix owl: <http://www.w3.org/2002/07/owl#> .\n"
    "@prefix proj: <https://example.org/weft/projection-vocab#> .\n"
    "@prefix task: <https://example.org/weft/intent/verification-task#> .\n"
)


TASK_SHAPES = "https://example.org/weft/intent/verification-task#"
REFUSED = "which an intent's shape graph does not allow"


def refused(subject, predicate=None):
    """The message that names a refused triple of ``subject``, and ``predicate`` when
    given."""
    pattern = f"holds {re.escape(subject)}"
    if predicate is not None:
        pattern += f" {re.escape(predicate)}"
    return f"{pattern}.*{REFUSED}"


FOCUS = f"<{TASK_SHAPES}RequirementShape>"
BLANK = r"_:\S+"


@pytest.mark.parametrize(
    ("change", "shapes", "message"),
    [
        (lambda text: 'kind = "x"\n' + text, None, r"unknown keys \['kind'\]"),
        (lambda text: text.replace('"requirement.rq"', '"absent.rq"'), None, "names no file"),
        (lambda text: text.replace('"requirement.rq"', '"../x.rq"'), None, "names no file"),
        (lambda text: text.replace("dictionary =", "issues ="), None, r"sources\.issues is not"),
        (lambda text: text.replace("RequirementShape", "Absent"), None, "not a node shape"),
        (lambda text: text.replace('label = "', 'label = "" #'), None, "label must be"),
        (lambda text: text + "[", None, r"intent\.toml: "),
        (
            None,
            PREFIXES + "task:RequirementShape sh:targetClass task:X .\n",
            refused(FOCUS, f"<{SH.targetClass}>"),
        ),
        (
            None,
            PREFIXES
            + "task:ExtraShape a sh:NodeShape ; sh:targetClass proj:Component ;\n"
            + "    sh:property [ sh:path proj:owner ; sh:minCount 1 ] .\n",
            refused(f"<{TASK_SHAPES}ExtraShape>"),
        ),
        (
            None,
            PREFIXES + "task:RequirementShape a rdfs:Class .\n",
            refused(FOCUS, f"<{RDF.type}> <{RDFS.Class}>"),
        ),
        (
            None,
            PREFIXES + "task:RequirementShape a owl:Class .\n",
            refused(FOCUS, f"<{RDF.type}> <http://www.w3.org/2002/07/owl#Class>"),
        ),
        (
            None,
            PREFIXES
            + "proj:Component a rdfs:Class ;\n"
            + "    sh:property [ sh:path proj:qualifiedName ; sh:minCount 1 ] .\n",
            refused(f"<{PROJECTION.Component}>"),
        ),
        (
            None,
            PREFIXES
            + "task:Kind rdfs:subClassOf task:Base . task:Base rdfs:subClassOf rdfs:Class .\n"
            + "task:RequirementShape a task:Kind .\n",
            refused(f"<{TASK_SHAPES}Base>"),
        ),
        (
            None,
            PREFIXES + 'task:RequirementShape sh:sparql [ sh:select "SELECT $this {}" ] .\n',
            refused(FOCUS, f"<{SH.sparql}>"),
        ),
        (
            None,
            PREFIXES
            + "task:RequirementShape sh:property [ sh:path proj:shortName ;\n"
            + '    sh:sparql [ sh:select "SELECT $this {}" ] ] .\n',
            f"holds {BLANK} {re.escape(f'<{SH.sparql}>')}",
        ),
        (
            None,
            PREFIXES + "task:RequirementShape sh:property [ sh:path task:p ; sh:node task:X ] .\n",
            f"holds {BLANK} {re.escape(f'<{SH.node}>')}",
        ),
        (
            None,
            PREFIXES
            + "task:RequirementShape sh:property [ sh:path [ sh:alternativePath ( task:p ) ] ] .\n",
            f"holds {BLANK} .*{REFUSED}",
        ),
        (
            None,
            PREFIXES + 'task:RequirementShape sh:property [ sh:path ( task:p "x" ) ] .\n',
            "not an IRI, an inverse of one, or a list",
        ),
        (
            None,
            PREFIXES
            + "task:RequirementShape sh:node task:X .\n"
            + 'task:X sh:property [ sh:path proj:shortName ; sh:pattern "^Q" ] .\n',
            refused(FOCUS, f"<{SH.node}>"),
        ),
        (
            None,
            PREFIXES
            + "task:RequirementShape sh:or ( [ sh:path proj:shortName ; sh:minCount 2 ]\n"
            + "    [ sh:path proj:verificationMethod ; sh:minCount 2 ] ) .\n",
            refused(FOCUS, f"<{SH['or']}>"),
        ),
        (
            None,
            PREFIXES
            + "task:RequirementShape sh:not [ sh:path proj:shortName ; sh:minCount 1 ] .\n",
            refused(FOCUS, f"<{SH['not']}>"),
        ),
        (
            None,
            PREFIXES
            + "task:RequiresOwner a sh:ConstraintComponent ;\n"
            + "    sh:parameter [ sh:path task:requiresOwner ] ;\n"
            + "    sh:validator [ a sh:SPARQLAskValidator ;\n"
            + '        sh:ask "ASK { $this proj:owner ?o }" ] .\n'
            + "task:RequirementShape task:requiresOwner true .\n",
            refused(FOCUS, f"<{TASK_SHAPES}requiresOwner>"),
        ),
        (
            None,
            PREFIXES
            + "task:Owned a sh:ConstraintComponent ;\n"
            + "    sh:parameter [ sh:path task:owned ] ;\n"
            + "    sh:propertyValidator [ a sh:SPARQLSelectValidator ;\n"
            + '        sh:select "SELECT $this WHERE { $this proj:owner ?o }" ] .\n'
            + "task:RequirementShape sh:property [ sh:path proj:shortName ; task:owned true ] .\n",
            refused(f"<{TASK_SHAPES}Owned>"),
        ),
        (
            None,
            PREFIXES
            + "task:RequirementShape sh:property [ sh:path proj:shortName ; task:owned true ] .\n",
            f"holds {BLANK} {re.escape(f'<{TASK_SHAPES}owned>')}",
        ),
    ],
)
def test_a_malformed_intent_definition_is_refused(tmp_path, change, shapes, message):
    with pytest.raises(IntentError, match=message):
        read_intent(TASK, copied_intent(tmp_path, change, shapes))


def test_an_intent_weft_does_not_ship_is_refused():
    with pytest.raises(IntentError, match="Weft ships no intent 'absent'"):
        read_intent("absent")
