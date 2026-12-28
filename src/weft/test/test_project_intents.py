"""A project's own intents: the reader, the model holon, the runner's provenance, the
service's tools, the command that runs one, and the commands that read none (decision 0010,
Project intents; docs/SPEC.md R7.9 to R7.13)."""

import json
import os
import re
import shutil
import sys
from collections import Counter

import pytest
from rdflib import OWL, PROV, RDF, RDFS, BNode, Graph, Literal, Namespace, URIRef, Variable
from rdflib.compare import isomorphic
from rdflib.term import Node

from weft import __version__, intent, profile, standard_library
from weft.configuration import CONFIGURATION_FILE, ConfigurationError, read_configuration
from weft.holons import (
    CGA,
    build_holons,
    capability,
    model_holon,
    source_holon,
    template,
    version_holon,
)
from weft.intent import (
    QUERIES,
    SH,
    IntentError,
    contract_version,
    project_intents,
    project_shape_graph,
    read_intent,
    read_project_intent,
    shipped_intents,
)
from weft.normative import escape_name
from weft.refs import RefError
from weft.runner import run_in_working_tree
from weft.test._checkout import ROOT, needs_checkout
from weft.test._fprime import git
from weft.test._model import CORPUS
from weft.vocabulary import CONTRACT_VERSION, ISSUE, MODEL, OSLC_RM, PROJECTION, TEST

BASE = "https://example.org/pump/"
REVIEW = "review"
TASK = "verification-task"
OUTSIDE = "https://example.org/outside"
SHAPES = Namespace(f"{BASE}intent/{REVIEW}/")
CLIENT = {"name": "weft-tests", "version": "1.0"}
MAJOR, MINOR, PATCH = contract_version(CONTRACT_VERSION)

PROJECT_FILE = f"""[project]
base = "{BASE}"
repository = "https://example.org/pump.git"
intents = "own/intents"

[model]
sources = ["*.sysml"]

[branch.main]
current = true

[intent.{TASK}]

[intent.{REVIEW}]
"""
WITHOUT_PROJECT_INTENTS = PROJECT_FILE.replace('intents = "own/intents"\n', "").replace(
    f"\n[intent.{REVIEW}]\n", ""
)
PUMP = """package Pump {
	requirement <'P-1'> delivery {
		doc /* The pump delivers a flow of at least 2 l/s. */
	}
	part pump;
}
"""
DEFINITION = f"""contract = "{CONTRACT_VERSION}"
label = "Review of a requirement"
focus = "RequirementShape"
version = "review.rq"

[sources]
dictionary = {{ shipped = "dictionary.rq" }}
"""
QUERY = f"""PREFIX proj: <{PROJECTION}>

CONSTRUCT {{ ?requirement a proj:Requirement ; proj:text ?text . }}
WHERE {{ ?requirement a proj:Requirement ; proj:text ?text . }}
"""
SHAPE = f"""@prefix : <{SHAPES}> .
@prefix owl: <{OWL}> .
@prefix proj: <{PROJECTION}> .
@prefix rdf: <{RDF}> .
@prefix rdfs: <{RDFS}> .
@prefix sh: <http://www.w3.org/ns/shacl#> .

<{BASE}intent/{REVIEW}> a owl:Ontology .
:RequirementShape a sh:NodeShape ; sh:property :TypeShape , :TextShape .
:TypeShape a sh:PropertyShape ; sh:path rdf:type ; sh:hasValue proj:Requirement .
:TextShape a sh:PropertyShape ; sh:path proj:text ; sh:minCount 1 .
"""
TOML_FILE = f"own/intents/{REVIEW}/intent.toml"
SHAPE_FILE = f"own/intents/{REVIEW}/shape.ttl"
QUERY_FILE = "own/intents/queries/review.rq"
FILES = {
    CONFIGURATION_FILE: PROJECT_FILE,
    "pump.sysml": PUMP,
    TOML_FILE: DEFINITION,
    SHAPE_FILE: SHAPE,
    QUERY_FILE: QUERY,
}


def write(top, files):
    for path, data in files.items():
        (top / path).parent.mkdir(parents=True, exist_ok=True)
        (top / path).write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))


def repository(top, files):
    """Return a repository at ``top`` whose branch ``main`` holds ``files`` in one commit."""
    if shutil.which("git") is None:
        pytest.skip("git is not on the path")
    top.mkdir()
    git(top, "init", "-q")
    git(top, "symbolic-ref", "HEAD", "refs/heads/main")
    git(top, "config", "core.autocrlf", "false")
    git(top, "config", "core.symlinks", "true")
    write(top, files)
    git(top, "add", "-A")
    git(top, "commit", "-q", "-m", "Add the pump")
    return top


@pytest.fixture
def pump(tmp_path):
    """A project that offers the intent ``verification-task`` Weft ships and its own intent
    ``review``."""
    return repository(tmp_path.resolve() / "pump", FILES)


def read(top, name=REVIEW):
    configuration = read_configuration(top / CONFIGURATION_FILE)
    return read_project_intent(top, configuration, name, CONFIGURATION_FILE)


def edited(top, changes):
    """Write and stage ``changes``, a map from a path to new contents or to a function of the
    text the file holds."""
    write(
        top,
        {
            path: change((top / path).read_text(encoding="utf-8")) if callable(change) else change
            for path, change in changes.items()
        },
    )
    git(top, "add", "-A")


def replaced(old, new):
    def change(text):
        assert old in text
        return text.replace(old, new)

    return change


def test_a_projects_intent_is_read_with_its_iris_under_the_projects_base(pump):
    definition = read(pump)
    assert (definition.name, definition.label) == (REVIEW, "Review of a requirement")
    assert definition.iri == f"{BASE}intent/{REVIEW}"
    assert definition.focus == SHAPES.RequirementShape
    assert set(definition.paths) == {SHAPES.TypeShape, SHAPES.TextShape}
    assert (URIRef(definition.iri), RDF.type, OWL.Ontology) in definition.shapes
    assert definition.origin == "project"
    assert definition.query_files == {"version": QUERY_FILE, "dictionary": "dictionary.rq"}
    assert definition.version_query == QUERY
    assert read_intent(TASK).origin == "shipped"


def test_an_intents_name_is_escaped_and_the_base_can_end_in_a_hash(pump):
    base, name = "https://example.org/pump#", "review 1.0"
    iri = f"{base}intent/review%201%2E0"
    assert project_shape_graph(base, name) == iri
    configuration = f'[project]\nbase = "{base}"\nintents = "own/intents"\n[intent."{name}"]\n'
    edited(
        pump,
        {
            CONFIGURATION_FILE: configuration,
            f"own/intents/{name}/intent.toml": DEFINITION,
            f"own/intents/{name}/shape.ttl": SHAPE.replace(f"{BASE}intent/{REVIEW}", iri),
        },
    )
    definition = read(pump, name)
    assert (definition.iri, str(definition.focus)) == (iri, f"{iri}/RequirementShape")


@pytest.mark.parametrize(
    "name", ["two words", 'a "quoted" name', "a<b>{c}|d^e`f", "Prüfung", "50%"]
)
def test_every_name_of_a_directory_gives_a_valid_iri_that_rdflib_accepts(pump, caplog, name):
    iri = project_shape_graph(BASE, name)
    assert re.fullmatch(rf"{re.escape(BASE)}intent/(?:[A-Za-z0-9_-]|%[0-9A-F]{{2}})+", iri)
    files = {
        f"own/intents/{name}/intent.toml": DEFINITION,
        f"own/intents/{name}/shape.ttl": SHAPE.replace(f"{BASE}intent/{REVIEW}", iri),
    }
    try:
        edited(pump, files)
    except OSError as error:
        pytest.skip(f"the file system refuses the name: {error}")
    assert read(pump, name).iri == iri
    assert caplog.records == []


def test_a_string_names_the_projects_query_and_the_table_a_shipped_one_of_the_same_name(pump):
    own = QUERY.replace("CONSTRUCT {", "CONSTRUCT\n{")
    edited(
        pump,
        {
            TOML_FILE: DEFINITION.replace('"review.rq"', '"dictionary.rq"'),
            "own/intents/queries/dictionary.rq": own,
        },
    )
    definition = read(pump)
    assert definition.version_query == own
    shipped = (QUERIES / "dictionary.rq").read_text(encoding="utf-8")
    assert definition.source_queries == {"dictionary": shipped}
    assert definition.query_files == {
        "version": "own/intents/queries/dictionary.rq",
        "dictionary": "dictionary.rq",
    }


def test_a_definition_with_crlf_line_ends_is_read_as_the_one_without(pump):
    expected = read(pump)
    changes = {path: FILES[path].replace("\n", "\r\n") for path in (TOML_FILE, SHAPE_FILE)}
    edited(pump, {**changes, QUERY_FILE: QUERY.replace("\n", "\r\n")})
    definition = read(pump)
    assert definition.version_query == expected.version_query
    assert definition.paths == expected.paths


def required(statements):
    """A change of the shape graph that adds ``ExtraShape``, a property shape of the focus
    shape that holds ``statements``."""
    return lambda text: (
        text.replace(":TypeShape , :TextShape", ":TypeShape , :TextShape , :ExtraShape")
        + f":ExtraShape a sh:PropertyShape ; {statements} .\n"
    )


OWNER = f"{SHAPES.ExtraShape.n3()} requires {PROJECTION.owner.n3()}"
COMPONENT = f"{SHAPES.ExtraShape.n3()} requires {PROJECTION.Component.n3()}"
STATED = f'contract = "{CONTRACT_VERSION}"\n'
FROM = replaced("\nWHERE", f"\nFROM <{OUTSIDE}>\nWHERE")
FROM_NAMED = replaced("\nWHERE", f"\nFROM NAMED <{OUTSIDE}>\nWHERE")
SERVICE = replaced("WHERE {", f"WHERE {{ SERVICE <{OUTSIDE}> {{ ?s ?p ?o }}")
NAMED_QUERY = f"{TOML_FILE}: version names {QUERY_FILE}"
UNPRODUCED = (
    f"{SHAPE_FILE}: a term required at Violation severity is one no query of the intent constructs"
)
REFUSED = {
    "an unknown key": (
        TOML_FILE,
        lambda text: 'kind = "x"\n' + text,
        f"{TOML_FILE}: unknown keys ['kind']",
    ),
    "no TOML": (TOML_FILE, lambda text: text + "[", f"{TOML_FILE}: "),
    "no label": (
        TOML_FILE,
        replaced("Review of a requirement", ""),
        f"{TOML_FILE}: label must be a non-empty",
    ),
    "no focus": (
        TOML_FILE,
        replaced("focus =", "# focus ="),
        f"{TOML_FILE}: focus must be a non-empty string",
    ),
    "no focus shape": (
        TOML_FILE,
        replaced('"RequirementShape"', '"Absent"'),
        f"{TOML_FILE}: focus names {SHAPES.Absent}, which is not a node shape",
    ),
    "an unknown adapter": (
        TOML_FILE,
        replaced("dictionary =", "jira ="),
        f"{TOML_FILE}: sources.jira is not",
    ),
    "projections that are no table": (
        TOML_FILE,
        replaced("[sources]", 'projections = "content"\n\n[sources]'),
        f"{TOML_FILE}: projections must be a table",
    ),
    "an unknown projection": (
        TOML_FILE,
        replaced("[sources]", '[projections]\nsummary = "review.rq"\n\n[sources]'),
        f"{TOML_FILE}: projections.summary is not one of ['content']",
    ),
    "a content query that names no file": (
        TOML_FILE,
        replaced("[sources]", '[projections]\ncontent = "absent.rq"\n\n[sources]'),
        "own/intents/queries/absent.rq: no such file",
    ),
    "definition not UTF-8": (TOML_FILE, b"\xff", f"{TOML_FILE} is not UTF-8"),
    "shapes not UTF-8": (SHAPE_FILE, b"# \xff", f"{SHAPE_FILE} is not UTF-8"),
    "query not UTF-8": (QUERY_FILE, b"# \xff", f"{QUERY_FILE} is not UTF-8"),
    "shapes not Turtle": (SHAPE_FILE, "<a> <b>", f"{SHAPE_FILE} is not Turtle"),
    "a comment in a query": (QUERY_FILE, lambda text: "# note\n" + text, f"{NAMED_QUERY}, which"),
    "no query": (QUERY_FILE, "CONSTRUCT {", f"{NAMED_QUERY}, which rdflib does not read"),
    "a SELECT query": (
        QUERY_FILE,
        "SELECT ?s WHERE { ?s ?p ?o }",
        f"{NAMED_QUERY}, which is not a CONSTRUCT query",
    ),
    "a FROM clause": (QUERY_FILE, FROM, f"{NAMED_QUERY}, which holds a FROM clause"),
    "a FROM NAMED clause": (
        QUERY_FILE,
        FROM_NAMED,
        f"{NAMED_QUERY}, which holds a FROM NAMED clause",
    ),
    "a SERVICE pattern": (QUERY_FILE, SERVICE, f"{NAMED_QUERY}, which holds a SERVICE pattern"),
    "an unreached triple": (
        SHAPE_FILE,
        lambda text: text + ":Other a sh:NodeShape .\n",
        f"{SHAPE_FILE} holds {SHAPES.Other.n3()}",
    ),
    "a target": (
        SHAPE_FILE,
        lambda text: text + ":RequirementShape sh:targetClass proj:Requirement .\n",
        f"{SHAPE_FILE} holds {SHAPES.RequirementShape.n3()} {SH.targetClass.n3()} "
        f"{PROJECTION.Requirement.n3()}, which the intent shape grammar does not allow",
    ),
    "a required predicate no query constructs": (
        SHAPE_FILE,
        required("sh:path proj:owner ; sh:minCount 1 ; sh:severity sh:Violation"),
        f"{UNPRODUCED}: {OWNER}",
    ),
    "the same with no severity": (
        SHAPE_FILE,
        required("sh:path proj:owner"),
        f"{UNPRODUCED}: {OWNER}",
    ),
    "a value stated only of another predicate": (
        SHAPE_FILE,
        required("sh:path proj:text ; sh:hasValue proj:Component"),
        f"{UNPRODUCED}: {COMPONENT}",
    ),
    "a shape graph of another base": (
        SHAPE_FILE,
        replaced(f"<{BASE}intent/{REVIEW}>", f"<{OUTSIDE}>"),
        f"{SHAPE_FILE} holds <{OUTSIDE}>",
    ),
    "shapes of another base": (
        SHAPE_FILE,
        replaced(f"@prefix : <{SHAPES}>", f"@prefix : <{OUTSIDE}/>"),
        f"{SHAPE_FILE} holds <{OUTSIDE}/RequirementShape>",
    ),
    "a shape in Weft's namespace": (
        SHAPE_FILE,
        replaced(f"@prefix : <{SHAPES}>", f"@prefix : <https://example.org/weft/intent/{REVIEW}#>"),
        f"{SHAPE_FILE} holds <https://example.org/weft/intent/{REVIEW}#RequirementShape>",
    ),
    "a property shape of another base": (
        SHAPE_FILE,
        replaced(":TextShape", f"<{OUTSIDE}>"),
        f"{SHAPE_FILE} holds {SHAPES.RequirementShape.n3()} {SH.property.n3()} <{OUTSIDE}>",
    ),
    "a hash in place of the slash": (
        SHAPE_FILE,
        replaced(f"@prefix : <{SHAPES}>", f"@prefix : <{BASE}intent/{REVIEW}#>"),
        f"{SHAPE_FILE} holds <{BASE}intent/{REVIEW}#RequirementShape>",
    ),
    "a relative IRI": (
        SHAPE_FILE,
        lambda text: text + "<a> <b> <c> .\n",
        f"{SHAPE_FILE} holds <{{directory}}/a> <{{directory}}/b> <{{directory}}/c>, which",
    ),
    "a version query that names no shipped file": (
        TOML_FILE,
        replaced('"review.rq"', '{ shipped = "absent.rq" }'),
        f"{TOML_FILE}: version names no file of",
    ),
    "a query under a directory": (
        TOML_FILE,
        replaced('"review.rq"', '"../queries/review.rq"'),
        f"{TOML_FILE}: version must name a file of own/intents/queries",
    ),
    "a shipped query as a string": (
        TOML_FILE,
        replaced('{ shipped = "dictionary.rq" }', '"dictionary.rq"'),
        "own/intents/queries/dictionary.rq: no such file",
    ),
    "a table with another key": (
        TOML_FILE,
        replaced('{ shipped = "dictionary.rq" }', '{ shipped = "dictionary.rq", at = "x" }'),
        f"{TOML_FILE}: sources.dictionary must name a file of own/intents/queries",
    ),
    "an own query as a shipped one": (
        TOML_FILE,
        replaced("dictionary.rq", "review.rq"),
        f"{TOML_FILE}: sources.dictionary names no file of",
    ),
    "a shipped query under a directory": (
        TOML_FILE,
        replaced("dictionary.rq", "../queries/dictionary.rq"),
        f"{TOML_FILE}: sources.dictionary names no file of",
    ),
    "a shipped query that is a list": (
        TOML_FILE,
        replaced('shipped = "dictionary.rq"', "shipped = [1]"),
        f"{TOML_FILE}: sources.dictionary names no file of",
    ),
    "no contract": (TOML_FILE, replaced(STATED, ""), f"{TOML_FILE}: the key 'contract' is not set"),
    "a contract that is no version": (
        TOML_FILE,
        replaced(STATED, 'contract = "0.15"\n'),
        f"{TOML_FILE}: contract: '0.15' is not three non-negative integers",
    ),
    "a contract that is a number": (
        TOML_FILE,
        replaced(STATED, "contract = 0.15\n"),
        f"{TOML_FILE}: contract: 0.15 is not three non-negative integers",
    ),
    **{
        f"contract {stated}": (
            TOML_FILE,
            replaced(STATED, f'contract = "{stated}"\nkey-of-another-version = 1\n'),
            f"{TOML_FILE}: contract states version {stated} of the graph contract, and the "
            f"installed version is {CONTRACT_VERSION}",
        )
        for stated in (
            f"{MAJOR}.{MINOR - 1}.{PATCH}",
            f"{MAJOR}.{MINOR + 1}.0",
            f"{MAJOR}.{MINOR}.{PATCH + 1}",
        )
    },
}
"""By case: the file changed, the change, and how the refusal begins after the intent's name, the
file it names first. ``{directory}`` is the ``file`` IRI of the intent's directory."""


@pytest.mark.parametrize("case", REFUSED)
def test_a_projects_intent_the_rules_refuse_is_refused_naming_the_intent_and_the_file(pump, case):
    path, change, message = REFUSED[case]
    edited(pump, {path: change})
    with pytest.raises(IntentError) as refused:
        read(pump)
    beginning = message.replace("{directory}", (pump / TOML_FILE).parent.as_uri())
    assert str(refused.value).startswith(f"the project's intent '{REVIEW}': {beginning}")


@pytest.mark.parametrize(
    ("path", "change"),
    [
        (SHAPE_FILE, required("sh:path proj:owner ; sh:minCount 1 ; sh:severity sh:Warning")),
        (TOML_FILE, replaced(STATED, f'contract = "{MAJOR}.{MINOR}.0"\n')),
    ],
)
def test_an_unproduced_warning_and_an_earlier_patch_version_are_read(pump, path, change):
    edited(pump, {path: change})
    assert read(pump).name == REVIEW


@pytest.mark.parametrize("path", [TOML_FILE, SHAPE_FILE, QUERY_FILE])
def test_a_file_of_the_definition_that_git_does_not_track_is_refused(pump, path):
    git(pump, "rm", "-q", "--cached", path)
    with pytest.raises(IntentError, match=rf"'review': {re.escape(path)}: git does not track it"):
        read(pump)


@pytest.mark.parametrize("path", [TOML_FILE, SHAPE_FILE, QUERY_FILE])
def test_a_tracked_file_that_is_a_symbolic_link_or_is_deleted_is_refused(pump, path):
    (pump / path).unlink()
    with pytest.raises(IntentError, match=rf"'review': {re.escape(path)} is tracked but missing"):
        read(pump)
    try:
        (pump / path).symlink_to(pump / "pump.sysml")
    except OSError as error:
        pytest.skip(f"symbolic links cannot be created here: {error}")
    with pytest.raises(IntentError, match=rf"{re.escape(path)} in the .* is a symbolic link"):
        read(pump)


OUTSIDE_THE_REPOSITORY = {
    "own/intents": TOML_FILE,
    f"own/intents/{REVIEW}": TOML_FILE,
    "own/intents/queries": QUERY_FILE,
    TOML_FILE: TOML_FILE,
    SHAPE_FILE: SHAPE_FILE,
    QUERY_FILE: QUERY_FILE,
}
"""Each path of the project's intents, and the file the refusal of a link in its place names."""


@pytest.mark.parametrize("staged", [False, True])
@pytest.mark.parametrize("path", OUTSIDE_THE_REPOSITORY)
def test_a_link_that_leads_outside_the_repository_is_refused(pump, tmp_path, path, staged):
    outside = tmp_path.resolve() / "outside"
    shutil.move(pump / path, outside)
    try:
        (pump / path).symlink_to(outside, target_is_directory=outside.is_dir())
    except OSError as error:
        pytest.skip(f"symbolic links cannot be created here: {error}")
    if staged:
        git(pump, "add", "-A")
    configuration = read_configuration(pump / CONFIGURATION_FILE)
    assert project_intents(pump, configuration, "weft.toml") == [REVIEW]
    with pytest.raises(IntentError) as refused:
        read(pump)
    message = str(refused.value)
    named = OUTSIDE_THE_REPOSITORY[path]
    assert message.startswith(f"the project's intent 'review': {named}")
    linked_directory = staged and path != named
    reason = (
        "git does not track it"
        if linked_directory
        else "is not a regular file (index mode 120000)"
        if staged
        else "is a symbolic link or lies under one"
    )
    assert reason in message


def test_an_intent_named_as_the_directory_of_queries_is_refused(pump):
    edited(
        pump,
        {
            "own/intents/queries/intent.toml": DEFINITION,
            "own/intents/queries/shape.ttl": SHAPE.replace(REVIEW, "queries"),
        },
    )
    with pytest.raises(IntentError, match="'queries': own/intents/queries is the directory of"):
        read(pump, "queries")


def test_the_definition_states_the_commit_head_names_and_whether_a_file_differs_from_it(pump):
    head = git(pump, "rev-parse", "HEAD")
    write(pump, {"pump.sysml": PUMP + "\n", "own/intents/other/intent.toml": "["})
    assert read(pump).working_tree == (head, False, ())
    for path in (TOML_FILE, SHAPE_FILE, QUERY_FILE):
        text = (pump / path).read_text(encoding="utf-8")
        write(pump, {path: text + "\n"})
        assert read(pump).working_tree == (head, True, (path,)), path
        git(pump, "add", path)
        assert read(pump).working_tree == (head, True, (path,)), path
        write(pump, {path: text})
        git(pump, "add", path)
    assert read(pump).working_tree == (head, False, ())
    git(pump, "config", "core.fileMode", "true")
    for path in (TOML_FILE, SHAPE_FILE, QUERY_FILE) if os.name == "posix" else ():
        (pump / path).chmod(0o755)
        assert read(pump).working_tree == (head, True, (path,)), path
        (pump / path).chmod(0o644)
    assert read(pump).working_tree == (head, False, ())
    index = (pump / ".git" / "index").read_bytes()
    read(pump)
    assert (pump / ".git" / "index").read_bytes() == index
    git(pump, "symbolic-ref", "HEAD", "refs/heads/unborn")
    assert read(pump).working_tree == (None, True, (QUERY_FILE, TOML_FILE, SHAPE_FILE))


def test_the_projects_intents_are_the_tables_that_name_a_directory_and_no_shipped_intent(pump):
    write(pump, {"own/intents/unnamed/shape.ttl": "<a> <b>"})
    configuration = read_configuration(pump / CONFIGURATION_FILE)
    assert project_intents(pump, configuration, "weft.toml") == [REVIEW]


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (
            replaced(f"[intent.{REVIEW}]", "[intent.reviw]"),
            'intent."reviw" names neither an intent Weft ships nor one of the project\'s; the '
            f"intents Weft ships are {shipped_intents()}, and the project's, in 'own/intents', "
            f"are ['{REVIEW}']",
        ),
        (replaced('intents = "own/intents"\n', ""), "project.intents is not set"),
        (replaced('"own/intents"', '"../intents"'), "project.intents must be a /-separated path"),
        (replaced('"own/intents"', '"absent"'), "project.intents names 'absent', which is no"),
    ],
)
def test_a_table_or_a_value_that_names_no_directory_is_refused(pump, change, message):
    edited(pump, {CONFIGURATION_FILE: change})
    configuration = read_configuration(pump / CONFIGURATION_FILE)
    with pytest.raises(ConfigurationError, match=rf"^weft\.toml: .*{re.escape(message)}"):
        project_intents(pump, configuration, "weft.toml")


def test_a_shipped_intents_file_that_is_not_utf_8_or_not_turtle_is_refused_by_name(
    tmp_path, monkeypatch
):
    directory = tmp_path / TASK
    shutil.copytree(intent.INTENTS / TASK, directory)
    (directory / "shape.ttl").write_text("<a> <b>", encoding="utf-8")
    with pytest.raises(IntentError, match=r"shape\.ttl is not Turtle"):
        read_intent(TASK, directory)
    (directory / "intent.toml").write_bytes(b"\xff")
    with pytest.raises(IntentError, match=r"intent\.toml is not UTF-8"):
        read_intent(TASK, directory)
    shutil.copytree(QUERIES, tmp_path / "queries")
    (tmp_path / "queries" / "requirement.rq").write_bytes(b"\xff")
    monkeypatch.setattr(intent, "QUERIES", tmp_path / "queries")
    with pytest.raises(IntentError, match=r"requirement\.rq is not UTF-8"):
        read_intent(TASK)


def served(top, library):
    """The project at ``top``, as the service reads it."""
    pytest.importorskip("sysmlv2")
    from weft.service import Project

    return Project(top, top / CONFIGURATION_FILE, None, library, None)


def run(project, name, ref="main", focus="P-1", client=CLIENT):
    from weft import service

    return service.run_intent(project, name, ref, focus, {service.CLIENT_INFO_KEY: client})


def listed(project):
    from weft import service

    return service.list_intents(project)


def provenance_of(ran):
    return Graph().parse(data=ran["provenance"], format="turtle")


def stated_of(record):
    """What ``record`` states of the working holon of the one run it records."""
    (run,) = set(record.subjects(PROV.wasDerivedFrom, None))
    assert re.fullmatch(r".*/holon/working/[0-9a-f]{32}", run)
    return {(term, value) for term, value in record.predicate_objects(run) if term in MODEL}


def test_the_listing_and_each_run_state_the_same_origin(pump, library):
    project = served(pump, library)
    origins = {entry["name"]: entry["origin"] for entry in listed(project)["intents"]}
    assert origins == {TASK: "shipped", REVIEW: "project"}
    ran = {name: run(project, name) for name in origins}
    assert {name: result["origin"] for name, result in ran.items()} == origins
    assert (ran[REVIEW]["passed"], ran[REVIEW]["findings"]) == (True, [])
    recorded = {MODEL.definitionHead, MODEL.definitionHeadNamesCommit}
    recorded |= {MODEL.definitionDiffersFromHead}
    assert recorded <= set(provenance_of(ran[REVIEW]).predicates())
    assert not recorded & set(provenance_of(ran[TASK]).predicates())


def test_a_run_reads_the_working_trees_definition_and_its_provenance_states_the_difference(
    pump, library
):
    project = served(pump, library)
    head = git(pump, "rev-parse", "HEAD")
    changed = 'sh:path proj:text ; sh:minCount 2 ; sh:message "One text is not two."'
    write(pump, {SHAPE_FILE: replaced("sh:path proj:text ; sh:minCount 1", changed)(SHAPE)})
    ran = run(project, REVIEW)
    assert [finding["message"] for finding in ran["findings"]] == ["One text is not two."]
    assert (ran["passed"], ran["content"], ran["commit"]) == (False, None, head)
    assert stated_of(provenance_of(ran)) == {
        (MODEL.definitionHeadNamesCommit, Literal(True)),
        (MODEL.definitionHead, Literal(head)),
        (MODEL.definitionDiffersFromHead, Literal(True)),
    }
    git(pump, "symbolic-ref", "HEAD", "refs/heads/unborn")
    write(pump, {SHAPE_FILE: SHAPE})
    ran = run(project, REVIEW)
    assert ran["passed"]
    assert stated_of(provenance_of(ran)) == {
        (MODEL.definitionHeadNamesCommit, Literal(False)),
        (MODEL.definitionDiffersFromHead, Literal(True)),
    }


BROKEN = "[intent.broken]\n"


def test_a_malformed_intent_fails_its_own_run_and_the_listing_and_no_other_run(pump, library):
    project = served(pump, library)
    write(pump, {"own/intents/broken/intent.toml": DEFINITION})
    write(pump, {"own/intents/broken/shape.ttl": "<a> <b>"})
    git(pump, "add", "-A")
    assert len(listed(project)["intents"]) == 2
    expected = {name: run(project, name) for name in (TASK, REVIEW)}
    write(pump, {CONFIGURATION_FILE: PROJECT_FILE + BROKEN})
    for name, before in expected.items():
        after = run(project, name)
        for ran in (before, after):
            del ran["provenance"]
        assert after == before
    named = "'broken': own/intents/broken/shape.ttl is not Turtle"
    with pytest.raises(IntentError, match=named):
        listed(project)
    with pytest.raises(IntentError, match=named):
        run(project, "broken")


def test_a_run_of_a_shipped_intent_reads_no_project_intent(pump, library, monkeypatch):
    from weft import runner

    def unread(*_):
        raise AssertionError("a project intent is read")

    monkeypatch.setattr(runner, "read_project_intent", unread)
    assert run(served(pump, library), TASK)["origin"] == "shipped"


def commanded(capsys, top, library, *arguments):
    """The status, the standard output, and the standard error of a ``weft`` command."""
    from weft.cli import main

    status = main(
        [
            *arguments,
            "--configuration",
            str(top / CONFIGURATION_FILE),
            "--library",
            str(library),
        ]
    )
    captured = capsys.readouterr()
    return status, captured.out, captured.err


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (replaced(f"[intent.{REVIEW}]", "[intent.reviw]"), 'intent."reviw" names neither'),
        (replaced('"own/intents"', '"absent"'), "names 'absent', which is no directory"),
        (lambda text: text, f'intent."{TASK}" names both'),
    ],
)
def test_the_listing_and_a_projects_run_refuse_a_table_or_a_value_that_names_no_one_intent(
    pump, library, capsys, change, message
):
    edited(pump, {CONFIGURATION_FILE: change})
    if "names both" in message:
        write(pump, {f"own/intents/{TASK}/intent.toml": DEFINITION})
    project = served(pump, library)
    errors = []
    for call in (lambda: listed(project), lambda: run(project, REVIEW)):
        with pytest.raises(ConfigurationError) as refused:
            call()
        errors.append(str(refused.value))
    status, written, error = commanded(
        capsys, pump, library, "intent", "run", REVIEW, "main", "--focus", "P-1"
    )
    assert (status, written) == (1, "")
    for text in (*errors, error):
        assert message in text
        if "names both" in message:
            assert str(intent.INTENTS / TASK) in text
            assert f"own/intents/{TASK}" in text


WITHOUT_A_PROJECT_TABLE = replaced(f"\n[intent.{REVIEW}]\n", "")(PROJECT_FILE)
SHARED: dict[str, str | bytes] = {
    f"own/intents/{TASK}/intent.toml": b"\xff",
    f"own/intents/{TASK}/shape.ttl": "<a> <b>",
}
PROJECT_PROBLEMS: dict[str, dict[str, str | bytes]] = {
    "a value that is no path": {
        CONFIGURATION_FILE: PROJECT_FILE.replace("own/intents", "../intents")
    },
    "a value that names no directory": {
        CONFIGURATION_FILE: PROJECT_FILE.replace("own/intents", "absent")
    },
    "a directory with a shipped intent's name": SHARED,
    "a table that names no directory": {CONFIGURATION_FILE: PROJECT_FILE + "[intent.reviw]\n"},
    "a malformed definition": {SHAPE_FILE: "<a> <b>"},
}
"""By problem with a project's intents: the files that state it."""


def ran_by_command(capsys, top, library, *arguments):
    """The status and the output of a ``weft intent run`` that starts, which writes nothing on
    standard error."""
    status, written, errors = commanded(capsys, top, library, "intent", "run", *arguments)
    assert errors == ""
    return status, json.loads(written)


def without_identifiers(ran):
    """``ran`` with its provenance as sorted lines, in which the identifiers and the times
    that differ between two runs are one placeholder each."""
    text = provenance_of(ran).serialize(format="ntriples")
    for pattern in (
        r"holon/working/[0-9a-f]+",
        r"(?<=urn:prov:)\w+:[0-9a-f-]+",
        r'"[^"]*"(?=\^\^<[^>]*#dateTime>)',
    ):
        text, count = re.subn(pattern, "_", text)
        assert count, pattern
    return {**ran, "provenance": sorted(text.splitlines())}


@pytest.mark.parametrize("problem", PROJECT_PROBLEMS)
def test_no_problem_with_a_projects_intents_stops_a_run_of_a_shipped_intent(
    pump, library, capsys, monkeypatch, problem
):
    arguments = (TASK, "main", "--focus", "P-1")
    project = served(pump, library)

    def runs():
        status, ran = ran_by_command(capsys, pump, library, *arguments)
        return without_identifiers(run(project, TASK)), status, without_identifiers(ran)

    write(pump, {CONFIGURATION_FILE: WITHOUT_PROJECT_INTENTS})
    expected = runs()
    assert expected[0]["origin"] == "shipped"
    write(pump, {**FILES, **PROJECT_PROBLEMS[problem]})

    def unlisted(*_):
        raise AssertionError("a project's directory is listed")

    monkeypatch.setattr(intent, "intent_directories", unlisted)
    assert runs() == expected


def test_a_table_that_names_no_shipped_intent_stops_every_run_without_the_intents_key(
    pump, library, capsys
):
    own = replaced('intents = "own/intents"\n', "")(PROJECT_FILE)
    write(pump, {CONFIGURATION_FILE: own})
    project, message = served(pump, library), f'intent."{REVIEW}" names neither'
    for call in (lambda: listed(project), lambda: run(project, TASK)):
        with pytest.raises(ConfigurationError, match=re.escape(message)):
            call()
    for command in (("intent", "run", TASK, "main", "--focus", "P-1"), ("report", "main")):
        status, written, error = commanded(capsys, pump, library, *command)
        assert (status, written) == (1, "")
        assert message in error


def pages(directory):
    return {
        path.relative_to(directory).as_posix(): path.read_bytes()
        for path in directory.rglob("*")
        if path.is_file()
    }


def core_outputs(capsys, top, library, site):
    """What each core command writes and ends with, and the pages ``weft docs`` writes."""
    commands = (("check",), ("validate",), ("report", "main"), ("report", "main", "--json"))
    ran = [commanded(capsys, top, library, *command) for command in commands]
    ran.append(commanded(capsys, top, library, "docs", "main", "--output", str(site)))
    written = pages(site)
    if site.exists():
        shutil.rmtree(site)
    return ran, written


@pytest.mark.parametrize(
    "problem",
    [
        SHARED,
        {**SHARED, CONFIGURATION_FILE: WITHOUT_A_PROJECT_TABLE},
        *(
            {CONFIGURATION_FILE: WITHOUT_A_PROJECT_TABLE.replace("own/intents", value)}
            for value in ("../intents", "absent", "pump.sysml")
        ),
    ],
)
def test_no_core_command_changes_with_a_shared_name_or_an_unused_intents_value(
    pump, library, capsys, tmp_path, problem
):
    pytest.importorskip("sysmlv2")
    write(pump, {CONFIGURATION_FILE: WITHOUT_PROJECT_INTENTS})
    expected = core_outputs(capsys, pump, library, tmp_path / "site")
    assert [status for status, _, _ in expected[0]] == [0, 0, 0, 0, 0]
    write(pump, {**FILES, **problem})
    assert core_outputs(capsys, pump, library, tmp_path / "site") == expected


def test_no_core_command_changes_with_a_malformed_project_intent(pump, library, capsys, tmp_path):
    pytest.importorskip("sysmlv2")

    def outputs():
        return core_outputs(capsys, pump, library, tmp_path / "site")

    write(pump, {CONFIGURATION_FILE: WITHOUT_PROJECT_INTENTS})
    expected = outputs()
    assert [status for status, _, _ in expected[0]] == [0, 0, 0, 0, 0]
    assert expected[1]
    for path, data in ((SHAPE_FILE, "<a> <b>"), (TOML_FILE, b"\xff"), (QUERY_FILE, FROM(QUERY))):
        write(pump, {**FILES, path: data})
        assert outputs() == expected, path


@pytest.mark.parametrize("value", ["../intents", "absent", "pump.sysml"])
def test_check_and_validate_do_not_read_the_intents_value(pump, library, capsys, value):
    pytest.importorskip("sysmlv2")
    write(pump, {CONFIGURATION_FILE: WITHOUT_PROJECT_INTENTS})
    expected = [commanded(capsys, pump, library, command) for command in ("check", "validate")]
    write(pump, {CONFIGURATION_FILE: PROJECT_FILE.replace("own/intents", value)})
    ran = [commanded(capsys, pump, library, command) for command in ("check", "validate")]
    assert ran == expected


def holon_graphs(top, library, configuration_text, *, runs=False):
    """Every named graph of the holons of the project at ``top`` with ``configuration_text``,
    without the times holonic records. ``runs`` builds the holons as a run of ``review`` does,
    and ``weft report`` builds them otherwise."""
    from weft.settings import Selection
    from weft.sources import read_sources
    from weft.versions import derive_refs

    write(top, {CONFIGURATION_FILE: configuration_text})
    file = top / CONFIGURATION_FILE
    configuration = read_configuration(file, profile.CONFIGURATION)
    versions = derive_refs(top, configuration, file, Selection(None, None), library)
    own = {REVIEW: read(top)} if runs else {}
    dataset = build_holons(
        configuration,
        versions,
        read_sources(top, configuration, versions),
        definitions={TASK: read_intent(TASK), **own},
        left_out={REVIEW} - set(own),
    )
    graphs = {}
    for name in dataset.backend.list_named_graphs():
        graphs[name] = graph = Graph()
        for triple in dataset.backend.get_graph(name):
            if triple[1] not in (CGA.refreshedAt, CGA.lastModified):
                graph.add(triple)
    return graphs


def test_every_holon_graph_holds_the_triples_it_held_without_the_projects_intent(pump, library):
    pytest.importorskip("sysmlv2")
    before = holon_graphs(pump, library, WITHOUT_PROJECT_INTENTS)
    left_out = holon_graphs(pump, library, PROJECT_FILE)
    assert set(left_out) == set(before)
    for name, graph in before.items():
        assert isomorphic(graph, left_out[name]), name
    offering = holon_graphs(pump, library, PROJECT_FILE, runs=True)
    assert set(before) <= set(offering)
    model = model_holon(BASE)
    template = URIRef(f"{model}/template/{REVIEW}/branch/main")
    stated = {triple for triple in offering[f"{model}/boundary"] if triple[0] == template}
    assert (template, RDF.type, CGA.PortalTemplate) in stated
    described = {*stated, (URIRef(model), CGA.offersTemplate, template)}
    # holonic's registry repeats the triples of each template, counts the repeated triples, and
    # counts the templates.
    registry = URIRef("urn:holarchy:registry")
    inventory = before.pop(str(registry))
    held, holds = set(inventory), set(offering[str(registry)])
    (counted,) = inventory.subjects(CGA["class"], CGA.PortalTemplate)
    counts = {(registry, CGA.tripleCount): len(described), (counted, CGA["count"]): 1}
    assert {triple[:2] for triple in held - holds} == set(counts)
    assert holds - held == described | {
        (subject, predicate, Literal(value.toPython() + counts[(subject, predicate)]))
        for subject, predicate, value in held - holds
    }
    changed = set()
    for name, graph in before.items():
        ground = {triple for triple in graph if not any(isinstance(t, BNode) for t in triple)}
        assert ground <= set(offering[name]), name
        if not isomorphic(graph, offering[name]):
            changed.add(name)
    assert changed
    assert all(name.startswith(model) for name in changed)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (
            replaced(f"[intent.{REVIEW}]", "[intent.reviw]"),
            'intent."reviw" names neither an intent Weft ships nor',
        ),
        (replaced('"own/intents"', '"absent"'), "project.intents names 'absent', which is no"),
    ],
)
def test_report_and_docs_refuse_a_table_that_names_no_intent_and_name_it(
    pump, library, capsys, tmp_path, change, message
):
    pytest.importorskip("sysmlv2")
    edited(pump, {CONFIGURATION_FILE: change})
    for command in (("report", "main"), ("docs", "main", "--output", str(tmp_path / "site"))):
        status, written, errors = commanded(capsys, pump, library, *command)
        assert (status, written) == (1, "")
        assert message in errors
    assert not (tmp_path / "site").exists()


def test_report_lists_no_directory_when_every_table_names_a_shipped_intent(pump, library, capsys):
    pytest.importorskip("sysmlv2")
    own = PROJECT_FILE.replace("own/intents", "absent").replace(f"\n[intent.{REVIEW}]\n", "")
    write(pump, {CONFIGURATION_FILE: own})
    status, _, errors = commanded(capsys, pump, library, "report", "main")
    assert (status, errors) == (0, "")


def test_the_command_the_function_and_the_service_give_one_result(
    pump, library, capsys, monkeypatch
):
    project = served(pump, library)
    from weft import runner, service

    client = {"name": "weft", "version": __version__}
    monkeypatch.setitem(sys.modules, "mcp", None)
    for name, origin in ((REVIEW, "project"), (TASK, "shipped")):
        tool = without_identifiers(run(project, name, client=client))
        status, command = ran_by_command(capsys, pump, library, name, "main", "--focus", "P-1")
        ran = runner.run_in_checkout(pump, name, "main", "P-1", library=library)
        function = json.loads(json.dumps(service.run_output(ran, *client.values())))
        assert without_identifiers(command) == without_identifiers(function) == tool
        assert (ran.origin, command["origin"]) == (origin, origin)
        assert status == (0 if command["passed"] else 1)
        assert list(command) == list(service.RunOutput.__annotations__)


def test_a_run_does_not_change_when_two_refs_share_a_derivation(pump, library, monkeypatch):
    pytest.importorskip("sysmlv2")
    from weft import runner, service, versions

    write(pump, {CONFIGURATION_FILE: PROJECT_FILE + "\n[branch.twin]\n"})
    git(pump, "commit", "-q", "-am", "Record a second branch")
    git(pump, "branch", "twin")

    def ran():
        return [
            without_identifiers(service.run_output(made, *CLIENT.values()))
            for name in (REVIEW, TASK)
            for ref in ("main", "twin")
            for made in (runner.run_in_checkout(pump, name, ref, "P-1", library=library),)
        ]

    shared = ran()
    monkeypatch.setattr(
        versions, "derive_commit", lambda *arguments: versions.derive_ref(*arguments[:-1])
    )
    assert ran() == shared
    assert [run["ref"] for run in shared] == ["refs/heads/main", "refs/heads/twin"] * 2
    assert [run["passed"] for run in shared] == [True, True, False, False]


def test_the_function_names_the_agent_and_reads_the_files_its_caller_gives(
    pump, library, monkeypatch
):
    pytest.importorskip("sysmlv2")
    from weft.runner import run_in_checkout
    from weft.settings import Selection
    from weft.standard_library import VARIABLE

    monkeypatch.setenv(VARIABLE, str(library))
    monkeypatch.chdir(pump.parent)
    root = pump.relative_to(pump.parent)
    ran = run_in_checkout(root, REVIEW, "refs/heads/main", "P-1")
    assert ran.agent == f"{BASE}agent/{escape_name(f'weft/{__version__}')}"
    assert ran.ref is not None
    assert (ran.focus, ran.ref.name) == (f"{BASE}requirement/P-1", "main")
    text = PROJECT_FILE.replace('sources = ["*.sysml"]', 'sources = ["absent/*.sysml"]')
    write(pump, {"other/weft.toml": text})
    git(pump, "add", "-A")
    ran = run_in_checkout(
        root,
        REVIEW,
        "main",
        "P-1",
        configuration=root / "other" / "weft.toml",
        selection=Selection(("*.sysml",)),
        agent="ci/7",
    )
    assert ran.agent == f"{BASE}agent/ci%2F7"
    assert ran.content is not None


def test_the_command_runs_with_the_project_options_it_is_given(
    pump, library, capsys, tmp_path, monkeypatch
):
    pytest.importorskip("sysmlv2")
    from weft.cli import main
    from weft.standard_library import VARIABLE

    monkeypatch.setenv(VARIABLE, str(tmp_path / "absent"))
    git(pump, "rm", "-q", CONFIGURATION_FILE)
    text = PROJECT_FILE.replace('sources = ["*.sysml"]', 'sources = ["absent/*.sysml"]')
    write(pump, {"other/weft.toml": text})
    git(pump, "add", "-A")
    options = {
        "--root": pump,
        "--configuration": pump / "other" / "weft.toml",
        "--sources": "*.sysml",
        "--library": library,
    }
    given = [str(part) for option in options.items() for part in option]
    assert main(["intent", "run", REVIEW, "main", "--focus", "P-1", *given]) == 0
    assert json.loads(capsys.readouterr().out)["passed"]


def test_the_command_writes_the_same_fields_with_the_json_option_and_without_it(
    pump, library, capsys
):
    arguments = ("intent", "run", REVIEW, "main", "--focus", "P-1")
    status, written, _ = commanded(capsys, pump, library, *arguments)
    status_with_option, written_with_option, _ = commanded(
        capsys, pump, library, *arguments, "--json"
    )
    without, with_option = json.loads(written), json.loads(written_with_option)
    assert (status, status_with_option, without["intent"]) == (0, 0, REVIEW)
    assert without_identifiers(with_option) == without_identifiers(without)


def test_the_command_runs_with_a_library_below_the_search_limit_when_the_deep_search_is_asked(
    pump, library, tmp_path, capsys
):
    nested = tmp_path / "nested"
    above = nested.joinpath("a", "b", "c", "d", "e", "f", "g", "h")
    above.mkdir(parents=True)
    shutil.copytree(library, above / "i")
    arguments = ("intent", "run", REVIEW, "main", "--focus", "P-1")
    status, written, errors = commanded(capsys, pump, nested, *arguments)
    assert (status, written) == (1, "")
    assert "at most 8 levels below it; give --deep-library-search" in errors
    status, written, errors = commanded(capsys, pump, nested, *arguments, "--deep-library-search")
    assert (status, json.loads(written)["passed"]) == (0, True)
    assert errors.splitlines() == [
        f"weft: the search of {nested} for the standard library is not limited in depth and "
        "can take minutes in a large directory"
    ]
    assert run(served(pump, nested), REVIEW)["passed"] is True


def test_the_python_call_refuses_a_directory_without_the_library_and_limits_its_default(
    pump, library, tmp_path, monkeypatch
):
    from weft.runner import run_in_checkout
    from weft.standard_library import VARIABLE, LibraryError

    empty = tmp_path / "empty"
    empty.mkdir()
    with pytest.raises(LibraryError, match="does not hold the SysML v2 standard library"):
        run_in_checkout(pump, REVIEW, "main", "P-1", library=empty)
    nested = tmp_path / "nested"
    above = nested.joinpath("a", "b", "c", "d", "e", "f", "g", "h")
    above.mkdir(parents=True)
    shutil.copytree(library, above / "i")
    monkeypatch.setenv(VARIABLE, str(nested))
    with pytest.raises(LibraryError, match="at most 8 levels below it"):
        run_in_checkout(pump, REVIEW, "main", "P-1")
    assert run_in_checkout(pump, REVIEW, "main", "P-1", library=nested).findings == []


def test_the_command_without_a_focus_ends_with_status_2(capsys):
    from weft.cli import main

    with pytest.raises(SystemExit) as ended:
        main(["intent", "run", REVIEW, "main"])
    assert ended.value.code == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "the following arguments are required: --focus" in captured.err


CANNOT_START = {
    "a refused definition": (
        {SHAPE_FILE: "<a> <b>"},
        (REVIEW, "main", "P-1"),
        f"the project's intent 'review': {SHAPE_FILE} is not Turtle",
    ),
    "an intent that is not offered": (
        {},
        ("reviw", "main", "P-1"),
        f"the model offers no intent 'reviw'; it offers ['{REVIEW}', '{TASK}']",
    ),
    "a table that names no intent": (
        {CONFIGURATION_FILE: PROJECT_FILE + "[intent.reviw]\n"},
        (REVIEW, "main", "P-1"),
        'intent."reviw" names neither an intent Weft ships nor',
    ),
    "a ref that is not recorded": (
        {},
        (REVIEW, "other", "P-1"),
        "'other' is not a recorded ref; the recorded refs are ['refs/heads/main']",
    ),
    "a name that a recorded branch and a recorded tag share": (
        {CONFIGURATION_FILE: f'{PROJECT_FILE}[tag.main]\ncommit = "{"0" * 40}"\n'},
        (REVIEW, "main", "P-1"),
        "'main' names more than one recorded ref; give its full name",
    ),
    "a focus that names no element": (
        {},
        (REVIEW, "main", "P-2"),
        "'P-2' is not the declared short name or qualified name of an element of",
    ),
}
"""By case: the files changed, the run's arguments, and a text of its error."""


@pytest.mark.parametrize("case", CANNOT_START)
def test_a_run_that_cannot_start_writes_the_error_the_function_raises_and_no_output(
    pump, library, capsys, case
):
    pytest.importorskip("sysmlv2")
    from weft.cli import one_line
    from weft.runner import run_in_checkout

    changes, (name, ref, focus), message = CANNOT_START[case]
    write(pump, changes)
    with pytest.raises(ValueError, match=re.escape(message)) as raised:
        run_in_checkout(pump, name, ref, focus, library=library)
    status, written, errors = commanded(
        capsys, pump, library, "intent", "run", name, ref, "--focus", focus
    )
    assert (status, written) == (1, "")
    assert errors == f"weft: {one_line(str(raised.value))}\n"


CORPUS_PATH = "models/profile-corpus"
CORPUS_INTENT = "issue-status"
SHAPED = Namespace(f"https://example.org/weft/profile-corpus/intent/{CORPUS_INTENT}/")
CORPUS_BASE = "https://example.org/weft/profile-corpus/"
ISSUES = "https://github.com/zwelz3/weft/issues/"
TICKETS = f"{CORPUS_BASE}ticket/"
CORPUS_PREREQUISITES = "prerequisites"
CORPUS_CONTENT = "maintenance"
CORPUS_SOURCES = ("issues-main", "test-inventory-main", "tickets-main")
CORPUS_MAIN = f"{CORPUS_BASE}holon/branch/main"


@pytest.fixture(scope="module")
def corpus(tmp_path_factory):
    """A repository built from the corpus's files, whose ``main`` holds them and whose test
    reports are read at its first commit."""
    if not CORPUS.is_dir():
        pytest.skip(f"no corpus model under {ROOT}")
    files = {
        f"{CORPUS_PATH}/{path.relative_to(CORPUS).as_posix()}": path.read_bytes()
        for path in sorted(CORPUS.rglob("*"))
        if path.is_file() and "__pycache__" not in path.parts
    }
    top = repository(tmp_path_factory.mktemp("corpus").resolve() / "checkout", files)
    first = git(top, "rev-parse", "HEAD")
    path = f"{CORPUS_PATH}/{CONFIGURATION_FILE}"
    text = files[path].decode("utf-8")
    write(top, {path: re.sub(r'^at = "[0-9a-f]{40}"', f'at = "{first}"', text, flags=re.MULTILINE)})
    git(top, "commit", "-q", "-a", "-m", "Read the test reports at the first commit")
    return top / CORPUS_PATH


def migration_sparql(title):
    """The SPARQL that docs/graph-contract.md gives under the comment ``title``, with the base
    and the intent of its example replaced by the corpus's."""
    contract = (ROOT / "docs" / "graph-contract.md").read_text(encoding="utf-8")
    (text,) = re.findall(
        rf"^  ```sparql\n  # {re.escape(title)}\n(.*?)^  ```$", contract, re.MULTILINE | re.DOTALL
    )
    return text.replace("https://example.org/pump-system/", CORPUS_BASE)


def commits_read(record):
    """The commit of each holon that each run of ``record`` read, as the rows of the query
    docs/graph-contract.md gives a reader of 0.20.0: the run, the holon, and the commit."""
    rows = record.query(migration_sparql("After (0.20.0)")).bindings
    found = {tuple(row[Variable(name)] for name in ("run", "holon", "commit")) for row in rows}
    assert len(found) == len(rows)
    return found


@needs_checkout
@pytest.mark.parametrize(
    ("focus", "issue", "state", "title", "tests"),
    [
        (
            "SYS-001",
            f"{ISSUES}21",
            "closed",
            "Write the Weft profile package and alignment file",
            {"pump.test_mass.test_dry_mass", "pump.test_mass.test_wet_mass"},
        ),
        ("SYS-002", f"{TICKETS}PROJ-7", "open", "Weigh the motor on the bench", set()),
    ],
)
def test_the_corpus_intent_runs_on_a_requirement_that_holds_what_it_requires(
    corpus, library, focus, issue, state, title, tests
):
    project = served(corpus, library)
    entries = {entry["name"]: entry for entry in listed(project)["intents"]}
    assert set(entries) == {CORPUS_INTENT, CORPUS_PREREQUISITES, CORPUS_CONTENT}
    entry = entries[CORPUS_INTENT]
    assert entry["origin"] == "project"
    assert entry["shape_graph"] == str(SHAPED).rstrip("/")
    ran = run(project, CORPUS_INTENT, focus=focus)
    assert (ran["passed"], ran["origin"], ran["findings"], ran["denial"]) == (
        True,
        "project",
        [],
        None,
    )
    content = Graph().parse(data=ran["content"], format="turtle")
    requirement = URIRef(f"{CORPUS_BASE}requirement/{focus}")
    assert (requirement, RDF.type, PROJECTION.Requirement) in content
    assert set(content.objects(requirement, OSLC_RM.trackedBy)) == {URIRef(issue)}
    assert set(content.subject_objects(ISSUE.state)) == {(URIRef(issue), Literal(state))}
    assert set(content.subject_objects(ISSUE.title)) == {(URIRef(issue), Literal(title))}
    assert {str(name) for name in content.objects(None, TEST.name)} == tests
    head = git(corpus, "rev-parse", "HEAD")
    record = provenance_of(ran)
    (working,) = set(record.subjects(PROV.wasDerivedFrom, None))
    assert commits_read(record) == {
        (working, URIRef(read), Literal(head))
        for read in (CORPUS_MAIN, *(source_holon(CORPUS_BASE, name) for name in CORPUS_SOURCES))
    }
    assert stated_of(record) == {
        (MODEL.definitionHeadNamesCommit, Literal(True)),
        (MODEL.definitionHead, Literal(head)),
        (MODEL.definitionDiffersFromHead, Literal(False)),
    }


@needs_checkout
def test_the_corpus_intent_names_the_paths_a_requirement_lacks(corpus, library):
    ran = run(served(corpus, library), CORPUS_INTENT, focus="SYS-003")
    assert (ran["passed"], ran["content"]) == (False, None)
    tracked = OSLC_RM.trackedBy.n3()
    assert {(finding["shape"], finding["path"]) for finding in ran["findings"]} == {
        (str(SHAPED.IssueShape), tracked),
        (str(SHAPED.IssueStateShape), f"{tracked}/{ISSUE.state.n3()}"),
    }


@needs_checkout
def test_the_command_runs_the_corpus_intent_and_passes(corpus, library, capsys):
    pytest.importorskip("sysmlv2")
    status, ran = ran_by_command(
        capsys, corpus, library, CORPUS_INTENT, "main", "--focus", "SYS-001"
    )
    assert (status, ran["passed"], ran["origin"], ran["findings"]) == (0, True, "project", [])
    assert ran["agent"] == {
        "iri": f"{CORPUS_BASE}agent/{escape_name(f'weft/{__version__}')}",
        "name": "weft",
        "version": __version__,
    }
    assert "@prefix iss: <https://example.org/weft/issue-vocab#> ." in ran["content"]
    assert "@prefix oslc_rm: <http://open-services.net/ns/rm#> ." in ran["content"]
    assert 'iss:title "Write the Weft profile package and alignment file"' in ran["content"]


@needs_checkout
def test_a_requirement_without_a_property_fails_the_function_and_the_command_by_its_path(
    corpus, library, capsys
):
    pytest.importorskip("sysmlv2")
    from weft.runner import run_in_checkout

    ran = run_in_checkout(corpus, CORPUS_INTENT, "main", "SYS-003", library=library)
    paths = {finding.path for finding in ran.findings}
    assert OSLC_RM.trackedBy.n3() in paths
    assert ran.content is None
    status, written = ran_by_command(
        capsys, corpus, library, CORPUS_INTENT, "main", "--focus", "SYS-003"
    )
    assert (status, written["passed"], written["content"]) == (1, False, None)
    assert {finding["path"] for finding in written["findings"]} == paths


@needs_checkout
def test_no_core_command_changes_with_the_corpus_intent(corpus, library, capsys, tmp_path):
    pytest.importorskip("sysmlv2")
    top = tmp_path.resolve() / "copy"
    shutil.copytree(corpus.parents[1], top)
    directory, site = top / CORPUS_PATH, tmp_path / "site"

    def outputs():
        ran = [
            commanded(capsys, directory, library, *command)
            for command in (
                ("check",),
                ("validate",),
                ("report", "main"),
                ("docs", "main", "--output", str(site)),
            )
        ]
        return ran, pages(site)

    offering = outputs()
    path = directory / CONFIGURATION_FILE
    text = path.read_text(encoding="utf-8")
    without = replaced(f'intents = "{CORPUS_PATH}/intents"\n', "")(text)
    for name in (CORPUS_INTENT, CORPUS_PREREQUISITES, CORPUS_CONTENT):
        without = replaced(f"[intent.{name}]\n", "")(without)
    path.write_text(without, encoding="utf-8")
    assert read_configuration(path).intents == ()
    assert outputs() == offering
    assert [status for status, _, _ in offering[0]] == [0, 0, 0, 0]


def counted_calls(monkeypatch):
    """The number of times a run derives, reads the sources, and builds the holons, by the
    function's name, counted from this call on."""
    from weft import holons, runner, versions

    calls: Counter[str] = Counter()

    def count(module, function):
        def call(*arguments, **keywords):
            calls[function.__name__] += 1
            return function(*arguments, **keywords)

        monkeypatch.setattr(module, function.__name__, call)

    count(versions, versions.derive_refs)
    count(runner, runner.read_sources)
    count(runner, holons.build_holons)
    return calls


def closing(corpus, directory):
    """A copy of the corpus under ``directory`` that closes the intent's ``issues-main``."""
    top = directory / "copy"
    shutil.copytree(corpus.parents[1], top)
    path = top / CORPUS_PATH / CONFIGURATION_FILE
    text = path.read_text(encoding="utf-8")
    closed = f'[intent.{CORPUS_INTENT}]\nclosed = ["issues-main"]\n'
    path.write_text(replaced(f"[intent.{CORPUS_INTENT}]\n", closed)(text), encoding="utf-8")
    return top


@needs_checkout
@pytest.mark.parametrize("closed", [False, True])
def test_the_runs_on_several_foci_are_those_of_one_call_per_focus_over_one_derivation(
    corpus, library, tmp_path, monkeypatch, closed
):
    pytest.importorskip("sysmlv2")
    from weft.runner import RunError, run_each_in_checkout, run_in_checkout
    from weft.service import run_output

    top = closing(corpus, tmp_path.resolve()) / CORPUS_PATH if closed else corpus
    foci = ["SYS-001", "SYS-099", "SYS-003", "SYS-002", "SYS-001"]

    def output(ran):
        if isinstance(ran, RunError):
            return str(ran)
        return without_identifiers(run_output(ran, *CLIENT.values()))

    alone = []
    for focus in foci:
        try:
            alone.append(
                output(run_in_checkout(top, CORPUS_INTENT, "main", focus, library=library))
            )
        except RunError as refused:
            alone.append(output(refused))
    calls = counted_calls(monkeypatch)
    together = run_each_in_checkout(top, CORPUS_INTENT, "main", foci, library=library)
    assert [output(ran) for ran in together] == alone
    assert calls == {"derive_refs": 1, "read_sources": 1, "build_holons": 1}
    assert [isinstance(ran, RunError) for ran in together] == [False, True, False, False, False]
    assert "'SYS-099' is not the declared short name" in str(together[1])
    completed = [ran for ran in together if not isinstance(ran, RunError)]
    if closed:
        assert all(ran.denial is not None and ran.content is None for ran in completed)
    else:
        assert [ran.content is not None for ran in completed] == [True, False, True, True]


def test_the_call_for_several_foci_builds_no_holon_when_it_refuses_each(pump, library, monkeypatch):
    pytest.importorskip("sysmlv2")
    from weft.runner import RunError, run_each_in_checkout

    calls = counted_calls(monkeypatch)
    refused = run_each_in_checkout(pump, REVIEW, "main", ["P-2", "P-3"], library=library)
    assert [str(error).split(" ", 1)[0] for error in refused] == ["'P-2'", "'P-3'"]
    assert all(isinstance(error, RunError) and error.__traceback__ is None for error in refused)
    assert calls == {"derive_refs": 1}
    with pytest.raises(TypeError, match="foci is the string 'P-1'"):
        run_each_in_checkout(pump, REVIEW, "main", "P-1", library=library)
    for arguments, message in (
        ((REVIEW, "main", ["P-1", None]), "no focus was given"),
        ((REVIEW, "other", ["P-1"]), "'other' is not a recorded ref"),
        (("reviw", "main", ["P-1"]), "the model offers no intent 'reviw'"),
    ):
        with pytest.raises(RunError, match=message):
            run_each_in_checkout(pump, *arguments, library=library)


@needs_checkout
def test_a_closed_input_ends_the_command_with_a_denial_that_names_the_template(
    corpus, library, capsys, tmp_path
):
    pytest.importorskip("sysmlv2")
    top = closing(corpus, tmp_path.resolve())
    status, ran = ran_by_command(
        capsys, top / CORPUS_PATH, library, CORPUS_INTENT, "main", "--focus", "SYS-001"
    )
    assert (status, ran["passed"], ran["content"], ran["health"]) == (1, False, None, None)
    assert ran["denial"]["template"] == (
        f"{CORPUS_BASE}holon/model/template/{CORPUS_INTENT}/source/issues-main"
    )


@needs_checkout
def test_a_closed_input_of_the_corpus_intent_ends_the_run_with_a_denial(corpus, library, tmp_path):
    top = closing(corpus, tmp_path.resolve())
    ran = run(served(top / CORPUS_PATH, library), CORPUS_INTENT, focus="SYS-001")
    assert ran["denial"] == {
        "template": f"{CORPUS_BASE}holon/model/template/{CORPUS_INTENT}/source/issues-main",
        "source": source_holon(CORPUS_BASE, "issues-main"),
    }
    head = git(top, "rev-parse", "HEAD")
    assert stated_of(provenance_of(ran)) == {
        (MODEL.definitionHeadNamesCommit, Literal(True)),
        (MODEL.definitionHead, Literal(head)),
        (MODEL.definitionDiffersFromHead, Literal(False)),
    }
    assert (ran["passed"], ran["content"], ran["origin"]) == (False, None, "project")


@needs_checkout
def test_the_model_holon_of_a_run_offers_the_corpus_intent_and_that_of_a_report_does_not(
    corpus, library
):
    pytest.importorskip("sysmlv2")
    from weft.settings import Selection
    from weft.sources import read_sources
    from weft.versions import derive_refs

    file = corpus / CONFIGURATION_FILE
    configuration = read_configuration(file, profile.CONFIGURATION)
    base = configuration.project_base()
    versions = derive_refs(corpus, configuration, file, Selection(None, None), library)
    sources = read_sources(corpus, configuration, versions)
    definition = read_project_intent(corpus, configuration, CORPUS_INTENT, "weft.toml")
    offered = capability(base, CORPUS_INTENT)
    offering = build_holons(
        configuration,
        versions,
        sources,
        definitions={CORPUS_INTENT: definition},
        left_out=[CORPUS_PREREQUISITES, CORPUS_CONTENT],
    )
    described = offering.backend.get_graph(f"{model_holon(base)}/interior")
    assert described.value(URIRef(offered), CGA.producesOutput) == URIRef(definition.iri)
    read = [source_holon(base, name) for name in CORPUS_SOURCES]
    assert {str(holon) for holon in described.objects(URIRef(offered), CGA.requiresInput)} == set(
        read
    )
    main = version_holon(base, configuration.current_ref())
    templates = offering.find_portal_templates(capability=offered)
    assert {(found.iri, found.source_iri) for found in templates} == {
        (f"{model_holon(base)}/template/{CORPUS_INTENT}/branch/main", main),
        *((iri.replace("/holon/", f"/holon/model/template/{CORPUS_INTENT}/"), iri) for iri in read),
    }
    with pytest.raises(ConfigurationError, match=rf'intent\."{CORPUS_INTENT}" names no intent'):
        build_holons(
            configuration, versions, sources, left_out=[CORPUS_PREREQUISITES, CORPUS_CONTENT]
        )
    leaving = build_holons(
        configuration,
        versions,
        sources,
        left_out=[CORPUS_INTENT, CORPUS_PREREQUISITES, CORPUS_CONTENT],
    )
    model = leaving.backend.get_graph(f"{model_holon(base)}/interior")
    assert (None, RDF.type, CGA.Capability) not in model
    assert leaving.find_portal_templates(capability=offered) == []


def content_of(ran):
    assert (ran["passed"], ran["health"], ran["findings"]) == (True, "intact", [])
    return Graph().parse(data=ran["content"], format="turtle")


@needs_checkout
def test_a_run_on_an_element_nothing_links_to_holds_its_names_and_its_definition(corpus, library):
    content = content_of(run(served(corpus, library), CORPUS_PREREQUISITES, focus="OPN-001"))
    (element,) = content.subjects(PROJECTION.shortName, Literal("OPN-001"))
    definition = content.value(element, PROJECTION.definition)
    assert set(content) == {
        (element, PROJECTION.shortName, Literal("OPN-001")),
        (element, PROJECTION.qualifiedName, Literal("PlantRequirements::sealMaterial")),
        (element, PROJECTION.definition, definition),
        (definition, PROJECTION.qualifiedName, Literal("PlantRequirements::OpenPoint")),
    }


@needs_checkout
def test_a_run_holds_the_trace_dependencies_of_the_kind_its_query_names_and_no_other(
    corpus, library, corpus_projection
):
    content = content_of(run(served(corpus, library), CORPUS_PREREQUISITES, focus="SYS-005"))
    client = URIRef(f"{CORPUS_BASE}requirement/SYS-005")
    supplier = URIRef(f"{CORPUS_BASE}requirement/SYS-003")
    held = set(content.subjects(PROJECTION.traceClient, client))
    drawn = set(corpus_projection.report.subjects(PROJECTION.traceClient, client))
    assert (len(held), len(drawn), held < drawn) == (2, 3, True)
    for dependency in held:
        assert set(content.objects(dependency, PROJECTION.traceSupplier)) == {supplier}
    assert (supplier, PROJECTION.shortName, Literal("SYS-003")) in content


def values_of(content, holder):
    """The items of each valued feature of ``holder`` in ``content``, in order, by the
    feature's name, or ``None`` for a value that is not read. A quantity is its number and
    the qualified and the short name of its unit, or the exponent of each factor of its unit by
    the factor's short name."""

    def stated(item):
        factors = {
            str(content.value(unit, PROJECTION.shortName)): content.value(
                factor, PROJECTION.exponent
            ).value
            for factor in content.objects(item, PROJECTION.unitFactor)
            for unit in content.objects(factor, PROJECTION.measurementReference)
        }
        if factors:
            return content.value(item, PROJECTION.numericValue), factors
        unit = content.value(item, PROJECTION.measurementReference)
        if unit is None:
            literal = content.value(item, PROJECTION.value)
            return content.value(item, PROJECTION.valueElement) if literal is None else literal
        names = (
            content.value(unit, term) for term in (PROJECTION.qualifiedName, PROJECTION.shortName)
        )
        return content.value(item, PROJECTION.numericValue), *names

    found = {}
    for feature in content.objects(holder, PROJECTION.valuedFeature):
        items = sorted(
            (content.value(item, PROJECTION.position).value, stated(item))
            for item in content.objects(feature, PROJECTION.valueItem)
        )
        unread = (feature, PROJECTION.unreadValue, None) in content
        found[str(content.value(feature, PROJECTION.featureName))] = (
            None if unread else [item for _, item in items]
        )
    return found


def assert_seal_kit(content, serial="SK-0007"):
    """Assert that ``content`` is what the intent ``maintenance`` hands over of SPR-001."""
    (element,) = content.subjects(PROJECTION.shortName, Literal("SPR-001"))
    assert set(content.objects(element, PROJECTION.documentation)) == {
        Literal("The seals and the grease that replace those of one pump. ")
    }
    assert values_of(content, element) == {
        "mass": [(Literal(2), Literal("SI::kilogram"), Literal("kg"))],
        "greaseDensity": [(Literal(900), {"kg": 1, "m": -3})],
        "packedMass": None,
        "serialNumber": [Literal(serial)],
        "inspectionDays": [Literal(30), Literal(90), Literal(365)],
    }
    (metadata,) = content.objects(element, PROJECTION.metadata)
    definition = content.value(metadata, PROJECTION.metadataDefinition)
    assert set(content.objects(definition, PROJECTION.qualifiedName)) == {
        Literal("PlantRequirements::Maintenance")
    }
    values = values_of(content, metadata)
    ((pump,), named) = values.pop("follows"), Literal("PlantRequirements::pump1")
    assert set(content.objects(pump, PROJECTION.qualifiedName)) == {named}
    assert values == {
        "crew": [Literal("mechanical")],
        "intervalDays": [Literal(90)],
        "tools": [Literal("hoist"), Literal("torque wrench")],
    }
    (storage,) = content.objects(metadata, PROJECTION.nestedFeature)
    assert set(content.objects(storage, PROJECTION.featureName)) == {Literal("storage")}
    assert values_of(content, storage) == {"shelf": [Literal(4)]}


@needs_checkout
def test_an_intent_reads_documentation_values_and_project_metadata_at_a_recorded_ref(
    corpus, library
):
    ran = run(served(corpus, library), CORPUS_CONTENT, focus="SPR-001")
    assert_seal_kit(content_of(ran))
    version = URIRef(f"{CORPUS_BASE}holon/branch/main")
    record = provenance_of(ran)
    head = Literal(git(corpus, "rev-parse", "HEAD"))
    assert {(holon, commit) for _, holon, commit in commits_read(record)} == {(version, head)}
    assert len(set(record.subjects(PROV.used, version))) == 2


def ran_on_working_tree(capsys, top, library, *arguments, focus="P-1", name=REVIEW):
    """The status, the output, and the lines on standard error of ``weft intent run
    --working-tree``."""
    status, written, errors = commanded(
        capsys, top, library, "intent", "run", name, "--working-tree", "--focus", focus, *arguments
    )
    return status, json.loads(written), errors.splitlines()


@needs_checkout
def test_an_intent_reads_the_element_content_the_working_tree_holds(
    corpus, library, capsys, tmp_path
):
    pytest.importorskip("sysmlv2")
    top = tmp_path.resolve() / "copy"
    shutil.copytree(corpus.parents[1], top)
    model = top / CORPUS_PATH / "requirements.sysml"
    text = model.read_text(encoding="utf-8")
    model.write_text(replaced("SK-0007", "SK-0008")(text), encoding="utf-8")
    status, ran, _ = ran_on_working_tree(
        capsys, top / CORPUS_PATH, library, focus="SPR-001", name=CORPUS_CONTENT
    )
    assert status == 0
    assert_seal_kit(content_of(ran), "SK-0008")
    assert_seal_kit(
        content_of(run(served(top / CORPUS_PATH, library), CORPUS_CONTENT, focus="SPR-001"))
    )


def migration_sparql(title):
    """The SPARQL that docs/graph-contract.md gives under the comment ``title``, with the base
    and the intent of its example replaced by the corpus's."""
    contract = (ROOT / "docs" / "graph-contract.md").read_text(encoding="utf-8")
    (text,) = re.findall(
        rf"^  ```sparql\n  # {re.escape(title)}\n(.*?)^  ```$", contract, re.MULTILINE | re.DOTALL
    )
    return text.replace("https://example.org/pump-system/", CORPUS_BASE)


@needs_checkout
def test_the_contracts_query_for_quantities_finds_both_forms_of_a_unit(corpus, library):
    content = content_of(run(served(corpus, library), CORPUS_CONTENT, focus="SPR-001"))
    found: dict[str, dict[str, int]] = {}
    for row in content.query(migration_sparql("Every quantity, in both forms (0.19.0)")).bindings:
        name, symbol = str(row[Variable("name")]), str(row[Variable("symbol")])
        found.setdefault(name, {})[symbol] = row[Variable("exponent")].value
    assert found == {"mass": {"kg": 1}, "greaseDensity": {"kg": 1, "m": -3}}


@needs_checkout
def test_an_integer_too_long_to_read_is_marked_and_stops_no_run(corpus, library, capsys, tmp_path):
    pytest.importorskip("sysmlv2")
    copy = tmp_path.resolve() / "copy"
    shutil.copytree(corpus.parents[1], copy)
    top = copy / CORPUS_PATH
    model = top / "requirements.sysml"
    line = 'attribute serialNumber : String = "SK-0007";'
    longest, longer = "7" * 4300, "7" * 4301
    declared = f"{line}\nattribute longest = {longest};\nattribute longer = {longer};"
    text = model.read_text(encoding="utf-8")
    model.write_text(replaced(line, declared)(text), encoding="utf-8")
    status, on_tree, _ = ran_on_working_tree(
        capsys, top, library, focus="SPR-001", name=CORPUS_CONTENT
    )
    git(copy, "commit", "-q", "-a", "-m", "State two long integers")
    at_ref = run(served(top, library), CORPUS_CONTENT, focus="SPR-001")
    assert (status, on_tree["passed"], at_ref["passed"]) == (0, True, True)
    for ran in (on_tree, at_ref):
        content = content_of(ran)
        values = values_of(content, content.value(None, PROJECTION.shortName, Literal("SPR-001")))
        assert values["longest"] == [Literal(int(longest))]
        assert values["longer"] is None


def closing_content(corpus, directory, intent=CORPUS_CONTENT):
    """A copy of the corpus under ``directory`` that closes the content projection for
    ``intent``."""
    top = directory / "copy"
    shutil.copytree(corpus.parents[1], top)
    path = top / CORPUS_PATH / CONFIGURATION_FILE
    text = path.read_text(encoding="utf-8")
    closed = f'[intent.{intent}]\nclosed = [{{ projection = "content" }}]\n'
    path.write_text(replaced(f"[intent.{intent}]\n", closed)(text), encoding="utf-8")
    return top / CORPUS_PATH


@needs_checkout
def test_a_run_that_asks_for_a_closed_content_projection_is_refused_by_the_projections_name(
    corpus, library, capsys, tmp_path
):
    top = closing_content(corpus, tmp_path.resolve())
    ran = run(served(top, library), CORPUS_CONTENT, focus="SPR-001")
    denial = {
        "template": f"{CORPUS_BASE}holon/model/template/{CORPUS_CONTENT}/branch/main"
        "/projection/content",
        "source": f"{CORPUS_BASE}holon/branch/main",
        "projection": "content",
    }
    assert (ran["denial"], ran["passed"], ran["content"]) == (denial, False, None)
    status, written = ran_by_command(
        capsys, top, library, CORPUS_CONTENT, "main", "--focus", "SPR-001"
    )
    assert (status, written["denial"]) == (1, denial)
    status, written, _ = ran_on_working_tree(
        capsys, top, library, focus="SPR-001", name=CORPUS_CONTENT
    )
    assert (status, written["denial"]["projection"]) == (1, "content")


@needs_checkout
def test_closing_the_content_projection_for_an_intent_that_does_not_read_it_is_refused(
    corpus, library, tmp_path
):
    top = closing_content(corpus, tmp_path.resolve(), CORPUS_INTENT)
    served(top, library)
    from weft.runner import run_in_checkout

    with pytest.raises(ConfigurationError, match=r"closes the projections \['content'\], which"):
        run_in_checkout(top, CORPUS_INTENT, "main", "SYS-001", library=library)


CORPUS_RUNS = {
    (CORPUS_PATH, CORPUS_CONTENT): (
        test_an_intent_reads_documentation_values_and_project_metadata_at_a_recorded_ref,
        test_an_intent_reads_the_element_content_the_working_tree_holds,
        test_a_run_that_asks_for_a_closed_content_projection_is_refused_by_the_projections_name,
    ),
    (CORPUS_PATH, CORPUS_INTENT): (
        test_the_corpus_intent_runs_on_a_requirement_that_holds_what_it_requires,
        test_the_corpus_intent_names_the_paths_a_requirement_lacks,
        test_a_closed_input_of_the_corpus_intent_ends_the_run_with_a_denial,
        test_the_command_runs_the_corpus_intent_and_passes,
    ),
    (CORPUS_PATH, CORPUS_PREREQUISITES): (
        test_a_run_on_an_element_nothing_links_to_holds_its_names_and_its_definition,
        test_a_run_holds_the_trace_dependencies_of_the_kind_its_query_names_and_no_other,
    ),
}


@needs_checkout
def test_a_model_of_this_repository_defines_an_intent_with_its_own_and_a_shipped_query():
    defined = {}
    for path in sorted((ROOT / "models").glob(f"*/{CONFIGURATION_FILE}")):
        configuration = read_configuration(path)
        try:
            names = project_intents(ROOT, configuration, str(path))
        except RefError as error:
            pytest.skip(f"{ROOT} is not a git checkout: {error}")
        for name in names:
            files = read_project_intent(ROOT, configuration, name, str(path)).query_files
            defined[(path.parent.relative_to(ROOT).as_posix(), name)] = set(files.values())
    assert set(defined) == set(CORPUS_RUNS)
    shipped = {path.name for path in QUERIES.iterdir()}
    assert any(files & shipped and files - shipped for files in defined.values())


WORKING_TREE = URIRef(f"{BASE}holon/working-tree")
EDITED = PUMP.replace("at least 2 l/s", "at least 3 l/s")
DRAFT = PUMP.replace("P-1", "P-9").replace("Pump", "Draft")


NO_TABLE = "weft: no source table is paired with refs/heads/main or with no ref"


def test_a_run_on_the_working_tree_reads_the_edited_file_and_names_head_and_what_git_does_not_track(
    pump, library, capsys
):
    pytest.importorskip("sysmlv2")
    head = git(pump, "rev-parse", "HEAD")
    write(pump, {".gitignore": "generated.sysml\n"})
    files = {"pump.sysml": EDITED, "draft.sysml": DRAFT, "generated.sysml": "not a model"}
    write(pump, files)
    before = git(pump, "status", "--porcelain")
    status, ran, errors = ran_on_working_tree(capsys, pump, library)
    assert (status, ran["passed"], ran["ref"], ran["commit"]) == (0, True, None, None)
    texts = set(Graph().parse(data=ran["content"], format="turtle").objects(None, PROJECTION.text))
    assert texts == {Literal("The pump delivers a flow of at least 3 l/s. ")}
    assert ran["working_tree"] == {
        "head": head,
        "differs_from_head": True,
        "changed": ["pump.sysml"],
        "untracked": ["draft.sysml", "generated.sysml"],
        "paired_ref": "refs/heads/main",
        "sources": [],
        "branch": "refs/heads/main",
        "left_out_sources": [],
    }
    record = provenance_of(ran)
    assert stated_of(record) == {
        (MODEL.workingTreeHead, Literal(head)),
        (MODEL.filesDifferFromHead, Literal(True)),
        (MODEL.definitionHeadNamesCommit, Literal(True)),
        (MODEL.definitionHead, Literal(head)),
        (MODEL.definitionDiffersFromHead, Literal(False)),
    }
    assert not list(record.predicate_objects(WORKING_TREE))
    assert not {MODEL.commit, MODEL.usedCommit, MODEL.refName} & set(record.predicates())
    assert (None, None, URIRef(f"{BASE}holon/branch/main")) not in record
    assert errors == [
        f"weft: read the working tree; these files differ from HEAD ({head}): pump.sysml",
        NO_TABLE,
        "weft: draft.sysml is not tracked by git and was not read",
        "weft: generated.sysml is not tracked by git and was not read",
    ]
    status, with_option, errors = ran_on_working_tree(capsys, pump, library, "--json")
    assert (status, errors) == (0, [])
    assert without_identifiers(with_option) == without_identifiers(ran)
    assert git(pump, "status", "--porcelain") == before
    status, errors = commanded(
        capsys, pump, library, "intent", "run", REVIEW, "--working-tree", "--focus", "P-9"
    )[::2]
    assert status == 1
    problem, *notes = errors.splitlines()
    assert "'P-9' is not the declared short name" in problem
    assert "of the working tree" in problem
    assert notes == [
        "weft: draft.sysml is not tracked by git and was not read",
        "weft: generated.sysml is not tracked by git and was not read",
    ]


def test_a_run_on_a_clean_working_tree_states_that_the_files_are_those_of_head(
    pump, library, capsys
):
    pytest.importorskip("sysmlv2")
    head = git(pump, "rev-parse", "HEAD")
    status, ran, errors = ran_on_working_tree(capsys, pump, library)
    assert (status, ran["commit"]) == (0, None)
    assert ran["working_tree"] == {
        "head": head,
        "differs_from_head": False,
        "changed": [],
        "untracked": [],
        "paired_ref": "refs/heads/main",
        "sources": [],
        "branch": "refs/heads/main",
        "left_out_sources": [],
    }
    assert (MODEL.filesDifferFromHead, Literal(False)) in stated_of(provenance_of(ran))
    assert errors == [
        f"weft: read the working tree; the files read are those of HEAD ({head})",
        NO_TABLE,
    ]
    _, recorded = ran_by_command(capsys, pump, library, REVIEW, "main", "--focus", "P-1")
    assert (ran["content"], ran["findings"]) == (recorded["content"], recorded["findings"])
    assert set(ran) - set(recorded) == {"working_tree"}


def test_every_kind_of_difference_from_head_is_named(pump, library, capsys):
    pytest.importorskip("sysmlv2")
    write(pump, {"old.sysml": DRAFT, "shapes/policy.ttl": ""})
    text = PROJECT_FILE.replace("intents =", 'shapes = ["shapes/*.ttl"]\nintents =')
    write(pump, {CONFIGURATION_FILE: text})
    git(pump, "add", "-A")
    git(pump, "commit", "-q", "-m", "Add a second source and a policy")
    git(pump, "rm", "-q", "old.sysml")
    write(pump, {"new.sysml": DRAFT, "shapes/policy.ttl": "# edited\n"})
    git(pump, "add", "new.sysml")
    write(pump, {CONFIGURATION_FILE: text + "\n", QUERY_FILE: QUERY + "\n"})
    _, ran, _ = ran_on_working_tree(capsys, pump, library)
    assert ran["working_tree"]["changed"] == [
        "new.sysml",
        "old.sysml",
        QUERY_FILE,
        "shapes/policy.ttl",
        CONFIGURATION_FILE,
    ]
    assert (MODEL.definitionDiffersFromHead, Literal(True)) in stated_of(provenance_of(ran))


def test_a_run_on_the_working_tree_needs_no_commit_and_no_recorded_ref_that_holds_the_model(
    pump, library, capsys
):
    pytest.importorskip("sysmlv2")
    git(pump, "symbolic-ref", "HEAD", "refs/heads/unborn")
    git(pump, "branch", "-D", "main")
    status, ran, errors = ran_on_working_tree(capsys, pump, library)
    assert (status, ran["working_tree"]["head"]) == (0, None)
    assert ran["working_tree"]["differs_from_head"] is True
    assert stated_of(provenance_of(ran)) == {
        (MODEL.filesDifferFromHead, Literal(True)),
        (MODEL.definitionHeadNamesCommit, Literal(False)),
        (MODEL.definitionDiffersFromHead, Literal(True)),
    }
    assert errors == ["weft: read the working tree; HEAD names no commit", NO_TABLE]


def test_a_run_on_a_recorded_ref_does_not_change_with_the_working_trees_model(
    pump, library, capsys
):
    pytest.importorskip("sysmlv2")
    arguments = (REVIEW, "main", "--focus", "P-1")
    before = ran_by_command(capsys, pump, library, *arguments)
    write(pump, {"pump.sysml": EDITED, "draft.sysml": DRAFT})
    after = ran_by_command(capsys, pump, library, *arguments)
    assert [without_identifiers(ran) for _, ran in (before, after)] == [
        without_identifiers(before[1])
    ] * 2
    assert "working_tree" not in after[1]


def test_the_service_runs_no_intent_on_the_working_tree(pump, library):
    project = served(pump, library)
    from weft import runner, service

    with pytest.raises(runner.RunError, match="None is not a recorded ref"):
        run(project, REVIEW, ref=None)
    ran = runner.run_in_working_tree(pump, REVIEW, "P-1", library=library)
    assert (ran.ref, ran.commit) == (None, None)
    with pytest.raises(ValueError, match="names no recorded ref"):
        service.run_output(ran, *CLIENT.values())


def test_a_run_on_the_working_tree_refuses_a_weft_toml_git_does_not_track(pump, library, capsys):
    pytest.importorskip("sysmlv2")
    git(pump, "rm", "-q", "--cached", CONFIGURATION_FILE)
    status, written, errors = commanded(
        capsys, pump, library, "intent", "run", REVIEW, "--working-tree", "--focus", "P-1"
    )
    assert (status, written) == (1, "")
    assert "names no file git tracks in the working tree" in errors
    write(pump, {CONFIGURATION_FILE: "not TOML"})
    assert (
        commanded(
            capsys, pump, library, "intent", "run", REVIEW, "--working-tree", "--focus", "P-1"
        )[2]
        == errors
    )
    with pytest.raises(RefError, match="names no file git tracks in the working tree"):
        run_in_working_tree(pump, REVIEW, "P-1", library=library)


@pytest.mark.parametrize("imported", [False, True])
def test_a_run_that_cannot_start_names_what_git_does_not_track(pump, library, capsys, imported):
    pytest.importorskip("sysmlv2")
    write(pump, {"generated.sysml": "package Lib { part def Motor; }\n"})
    if imported:
        edit = replaced("part pump;", "private import Lib::*;\n\tpart pump : Motor;")
        write(pump, {"pump.sysml": edit(PUMP)})
    status, written, errors = commanded(
        capsys,
        pump,
        library,
        "intent",
        "run",
        REVIEW,
        "--working-tree",
        "--json",
        "--focus",
        "P-1" if imported else "Lib",
    )
    problem, note = errors.splitlines()
    assert (status, written) == (1, "")
    assert ("unresolved reference" if imported else "is not the declared short name") in problem
    assert note == "weft: generated.sysml is not tracked by git and was not read"


def test_the_files_of_a_submodule_and_of_a_nested_repository_are_listed(pump, library, tmp_path):
    pytest.importorskip("sysmlv2")
    text = PROJECT_FILE.replace('sources = ["*.sysml"]', 'sources = ["*.sysml", "*/*.sysml"]')
    assert text != PROJECT_FILE
    write(pump, {CONFIGURATION_FILE: text})
    other = repository(tmp_path.resolve() / "other", {"library.sysml": DRAFT})
    git(pump, "clone", "-q", str(other), "nested")
    git(pump, "clone", "-q", str(other), "module")
    git(pump, "-c", "advice.addEmbeddedRepo=false", "add", "module")
    write(pump, {"module/draft.sysml": DRAFT, "nested/readme.txt": ""})
    ran = run_in_working_tree(pump, REVIEW, "P-1", library=library)
    assert ran.working_tree is not None
    assert ran.working_tree.untracked == (
        "module/draft.sysml",
        "module/library.sysml",
        "nested/library.sysml",
    )


def test_the_paths_of_a_project_in_a_subdirectory_are_from_the_top_level(tmp_path, library):
    pytest.importorskip("sysmlv2")
    top = repository(
        tmp_path.resolve() / "top", {f"model/{path}": data for path, data in FILES.items()}
    )
    text = PROJECT_FILE.replace('"own/intents"', '"model/own/intents"')
    write(top, {f"model/{CONFIGURATION_FILE}": text})
    git(top, "commit", "-q", "-a", "-m", "Name the directory from the top level")
    write(top, {"model/pump.sysml": EDITED, "model/draft.sysml": DRAFT, "other.sysml": DRAFT})
    ran = run_in_working_tree(top / "model", REVIEW, "P-1", library=library)
    assert ran.working_tree is not None
    assert ran.working_tree.changed == ("model/pump.sysml",)
    assert ran.working_tree.untracked == ("model/draft.sysml",)


def test_a_run_on_the_working_tree_reads_the_library_it_is_given(
    pump, library, tmp_path, monkeypatch
):
    pytest.importorskip("sysmlv2")
    monkeypatch.setenv(standard_library.VARIABLE, str(tmp_path / "from-environment"))
    given = tmp_path / "given"
    with pytest.raises(standard_library.LibraryError, match=re.escape(str(given))):
        run_in_working_tree(pump, REVIEW, "P-1", library=given)
    assert run_in_working_tree(pump, REVIEW, "P-1", library=library).content is not None


CORPUS_TREE = URIRef(f"{CORPUS_BASE}holon/working-tree")
CORPUS_TABLES = [
    "issues-main",
    "test-inventory-main",
    "test-results-682ff15",
    "test-results-794dd92",
    "tickets-main",
]
"""The source tables of the corpus that name its current ref or no ref."""


@pytest.fixture
def corpus_copy(corpus, tmp_path):
    shutil.copytree(corpus.parents[1], tmp_path / "copy")
    return tmp_path.resolve() / "copy" / CORPUS_PATH


@needs_checkout
def test_a_run_on_the_working_tree_reads_the_source_holons_files_from_it(
    corpus_copy, library, capsys
):
    pytest.importorskip("sysmlv2")
    head = git(corpus_copy, "rev-parse", "HEAD")
    title = "Write the Weft profile package and alignment file"
    issues = (corpus_copy / "issues.csv").read_text(encoding="utf-8")
    write(corpus_copy, {"issues.csv": replaced(title, "Edited title")(issues)})
    status, ran, errors = ran_on_working_tree(
        capsys, corpus_copy, library, focus="SYS-001", name=CORPUS_INTENT
    )
    assert (status, ran["findings"], ran["denial"]) == (0, [], None)
    content = Graph().parse(data=ran["content"], format="turtle")
    assert set(content.objects(None, ISSUE.title)) == {Literal("Edited title")}
    assert {str(name) for name in content.objects(None, TEST.name)} == {
        "pump.test_mass.test_dry_mass",
        "pump.test_mass.test_wet_mass",
    }
    assert ran["working_tree"]["changed"] == [f"{CORPUS_PATH}/issues.csv"]
    record = provenance_of(ran)
    assert stated_of(record) == {
        (MODEL.workingTreeHead, Literal(head)),
        (MODEL.filesDifferFromHead, Literal(True)),
        (MODEL.definitionHeadNamesCommit, Literal(True)),
        (MODEL.definitionHead, Literal(head)),
        (MODEL.definitionDiffersFromHead, Literal(False)),
    }
    for read in (CORPUS_TREE, *(source_holon(CORPUS_BASE, name) for name in CORPUS_SOURCES)):
        assert not list(record.predicate_objects(URIRef(read)))
    state = ran["working_tree"]
    assert state["sources"] == CORPUS_TABLES
    assert (state["branch"], state["left_out_sources"]) == ("refs/heads/main", [])
    assert errors[1] == (
        "weft: read the source tables paired with refs/heads/main or with no ref: "
        f"{', '.join(CORPUS_TABLES)}"
    )


def values_of_model_terms(record):
    """The values of each term of the model vocabulary for each subject of ``record``."""
    values: dict[tuple[Node, Node], set[Node]] = {}
    for subject, predicate, value in record:
        if predicate in MODEL:
            values.setdefault((subject, predicate), set()).add(value)
    return values


@needs_checkout
def test_the_records_of_runs_on_the_working_tree_and_on_a_ref_merge_without_a_conflict(
    corpus_copy, library, capsys
):
    pytest.importorskip("sysmlv2")

    def on_the_working_tree():
        _, ran, _ = ran_on_working_tree(
            capsys, corpus_copy, library, focus="SYS-001", name=CORPUS_INTENT
        )
        return provenance_of(ran)

    _, recorded = ran_by_command(
        capsys, corpus_copy, library, CORPUS_INTENT, "main", "--focus", "SYS-001"
    )
    clean = on_the_working_tree()
    git(corpus_copy, "commit", "-q", "--allow-empty", "-m", "Move HEAD")
    issues = (corpus_copy / "issues.csv").read_text(encoding="utf-8")
    write(corpus_copy, {"issues.csv": issues.replace("alignment file", "Edited title")})
    dirty = on_the_working_tree()
    merged = provenance_of(recorded) + clean + dirty
    values = values_of_model_terms(merged)
    assert {predicate for _, predicate in values} >= {
        MODEL.usedCommit,
        MODEL.workingTreeHead,
        MODEL.filesDifferFromHead,
        MODEL.definitionHeadNamesCommit,
        MODEL.definitionHead,
        MODEL.definitionDiffersFromHead,
    }
    assert {len(found) for found in values.values()} == {1}
    assert set(merged.objects(None, MODEL.filesDifferFromHead)) == {Literal(True), Literal(False)}
    assert len(set(merged.objects(None, MODEL.workingTreeHead))) == 2


@needs_checkout
def test_the_records_of_runs_on_a_ref_merge_after_head_or_the_definition_changes(
    corpus_copy, library
):
    project = served(corpus_copy, library)
    records, heads = [], [git(corpus_copy, "rev-parse", "HEAD")]
    records.append(provenance_of(run(project, CORPUS_INTENT, focus="SYS-001")))
    git(corpus_copy, "checkout", "-q", "-b", "work")
    git(corpus_copy, "commit", "-q", "--allow-empty", "-m", "Move HEAD")
    heads.append(git(corpus_copy, "rev-parse", "HEAD"))
    records.append(provenance_of(run(project, CORPUS_INTENT, focus="SYS-001")))
    definition = f"intents/{CORPUS_INTENT}/intent.toml"
    edited = (corpus_copy / definition).read_text(encoding="utf-8") + "\n"
    write(corpus_copy, {definition: edited})
    records.append(provenance_of(run(project, CORPUS_INTENT, focus="SYS-001")))
    records.append(provenance_of(run(project, CORPUS_PREREQUISITES, focus="SYS-001")))
    merged = Graph()
    for record in records:
        merged += record
    assert {len(found) for found in values_of_model_terms(merged).values()} == {1}
    assert not list(merged.predicate_objects(URIRef(str(SHAPED).rstrip("/"))))
    found = merged.query(migration_sparql("After (0.17.0)")).bindings
    assert len({row[Variable("run")] for row in found}) == len(found) == 3
    assert {(row[Variable("head")], row[Variable("differs")]) for row in found} == {
        (Literal(heads[0]), Literal(False)),
        (Literal(heads[1]), Literal(False)),
        (Literal(heads[1]), Literal(True)),
    }


@needs_checkout
def test_the_contracts_query_finds_a_run_that_a_closed_input_ends(corpus, library, tmp_path):
    top = closing(corpus, tmp_path.resolve())
    ran = run(served(top / CORPUS_PATH, library), CORPUS_INTENT, focus="SYS-001")
    assert ran["denial"] is not None
    record = provenance_of(ran)
    of_version = URIRef(template(CORPUS_BASE, CORPUS_INTENT, "branch", "main"))
    (traversal,) = record.subjects(PROV.used, of_version)
    (row,) = record.query(migration_sparql("After (0.17.0)")).bindings
    assert row[Variable("run")] == record.value(traversal, PROV.generated)
    assert row[Variable("head")] == Literal(git(top, "rev-parse", "HEAD"))


@needs_checkout
def test_the_contracts_update_converts_a_record_that_an_earlier_version_wrote(corpus, library):
    record = provenance_of(run(served(corpus, library), CORPUS_INTENT, focus="SYS-001"))
    (working,) = set(record.subjects(PROV.wasDerivedFrom, None))
    shape_graph = URIRef(str(SHAPED).rstrip("/"))
    earlier = Graph()
    for subject, predicate, value in record:
        moved = subject == working and predicate in MODEL
        earlier.add((shape_graph if moved else subject, predicate, value))
    (row,) = earlier.query(migration_sparql("Before (0.15.4 to 0.16.3)")).bindings
    assert row[Variable("head")] == Literal(git(corpus, "rev-parse", "HEAD"))
    earlier.update(migration_sparql("Convert one record (0.15.4 to 0.16.3)"))
    assert set(earlier) == set(record)


SHIPPED_TABLE = f"\n[intent.{TASK}]\n"
PINNED_TABLES = ("issues-main", "test-inventory-main")
"""The source tables that the two intents of the merge test read between them, and that the
test gives a commit."""


def pinned(top, commit):
    """Write the configuration of ``top`` with each table of :data:`PINNED_TABLES` read at
    ``commit``, and with the shipped intent offered."""
    text = (top / CONFIGURATION_FILE).read_text(encoding="utf-8")
    for name in PINNED_TABLES:
        text = re.sub(
            rf'(\[source\.{name}\]\n(?:(?!at = )[^\[\n]+\n)*)(?:at = "[0-9a-f]+"\n)?',
            rf'\1at = "{commit}"\n',
            text,
        )
    write(top, {CONFIGURATION_FILE: text.replace(SHIPPED_TABLE, "") + SHIPPED_TABLE})


def several_values(record):
    """Each subject and term of the model vocabulary that has several values in ``record``."""
    return {key for key, found in values_of_model_terms(record).items() if len(found) > 1}


@needs_checkout
@pytest.mark.parametrize("name", [CORPUS_INTENT, TASK])
def test_the_records_of_runs_on_a_ref_merge_after_the_ref_moves_or_a_source_is_read_elsewhere(
    corpus_copy, library, capsys, name
):
    """The second run follows a move of ``main``, and the third a change of the commit two
    source tables are read at."""
    pytest.importorskip("sysmlv2")
    version = URIRef(CORPUS_MAIN)
    reads = {URIRef(source_holon(CORPUS_BASE, table)) for table in PINNED_TABLES}
    first = git(corpus_copy, "rev-parse", "HEAD")
    pinned(corpus_copy, first)
    git(corpus_copy, "commit", "-q", "-a", "-m", "Offer the shipped intent")
    merged, expected = Graph(), set()
    heads: list[str] = []
    for step in ("as committed", "after main moves", "after the tables name another commit"):
        if step == "after main moves":
            git(corpus_copy, "commit", "-q", "--allow-empty", "-m", "Move main")
        if step == "after the tables name another commit":
            pinned(corpus_copy, heads[-1])
            git(corpus_copy, "commit", "-q", "-a", "-m", "Read two tables at another commit")
        heads.append(git(corpus_copy, "rev-parse", "HEAD"))
        read_at = heads[1] if len(heads) == 3 else first
        _, ran = ran_by_command(capsys, corpus_copy, library, name, "main", "--focus", "SYS-001")
        record = provenance_of(ran)
        (working,) = set(record.subjects(PROV.wasDerivedFrom, None))
        traversed = set(record.objects(working, PROV.wasDerivedFrom))
        assert version in traversed and traversed & reads
        expected.add((working, version, Literal(heads[-1])))
        expected |= {(working, source, Literal(read_at)) for source in traversed & reads}
        merged += record
    assert len(set(heads)) == 3
    assert not several_values(merged)
    assert not {MODEL.commit, MODEL.sourceCommit} & set(merged.predicates())
    found = commits_read(merged)
    assert found >= expected
    assert len({(working, holon) for working, holon, _ in found}) == len(found)
    for read in (version, *reads):
        assert set(merged.predicates(read)) <= {MODEL.refName}


@needs_checkout
@pytest.mark.parametrize("name", [CORPUS_INTENT, TASK])
def test_the_records_of_runs_on_the_working_tree_merge_after_a_source_is_read_elsewhere(
    corpus_copy, library, capsys, name
):
    pytest.importorskip("sysmlv2")
    reads = {URIRef(source_holon(CORPUS_BASE, table)) for table in PINNED_TABLES}
    merged, expected = Graph(), set()
    for _ in range(2):
        commit = git(corpus_copy, "rev-parse", "HEAD")
        pinned(corpus_copy, commit)
        _, ran, _ = ran_on_working_tree(capsys, corpus_copy, library, focus="SYS-001", name=name)
        record = provenance_of(ran)
        (working,) = set(record.subjects(PROV.wasDerivedFrom, None))
        traversed = set(record.objects(working, PROV.wasDerivedFrom))
        assert traversed & reads
        expected |= {(working, source, Literal(commit)) for source in traversed & reads}
        merged += record
        git(corpus_copy, "commit", "-q", "-a", "-m", "Read two tables at a commit")
    assert not several_values(merged)
    assert commits_read(merged) == expected
    assert len({commit for _, _, commit in expected}) == 2
    for read in (CORPUS_TREE, *reads):
        assert not list(merged.predicate_objects(read))


def record_before_0_20(record):
    """``record`` as 0.19.0 wrote it: each commit on the holon read, a version holon's as
    ``mdl:commit`` and a source holon's as ``mdl:sourceCommit``."""
    earlier = Graph()
    for subject, predicate, value in record:
        if predicate != MODEL.usedCommit:
            earlier.add((subject, predicate, value))
    for _, holon, commit in commits_read(record):
        term = MODEL.sourceCommit if "/holon/source/" in holon else MODEL.commit
        earlier.add((holon, term, commit))
    return earlier


@needs_checkout
def test_the_contracts_update_converts_a_record_whose_commits_are_on_the_holons_read(
    corpus, library
):
    project = served(corpus, library)
    for name, focus in ((CORPUS_CONTENT, "SPR-001"), (CORPUS_INTENT, "SYS-001")):
        record = provenance_of(run(project, name, focus=focus))
        earlier = record_before_0_20(record)
        assert not list(earlier.triples((None, MODEL.usedCommit, None)))
        rows = earlier.query(migration_sparql("Before (0.19.0 and earlier)")).bindings
        assert {
            tuple(row[Variable(name)] for name in ("run", "holon", "commit")) for row in rows
        } == commits_read(record)
        assert rows
        earlier.update(migration_sparql("Convert one record (0.19.0 and earlier)"))
        assert set(earlier) == set(record)


@needs_checkout
def test_the_contracts_note_reads_and_converts_a_graph_of_an_earlier_record_and_later_ones(
    corpus_copy, library, capsys
):
    """The later records are of a run on the ref after it moved and of a run on the working
    tree, which states no commit and reads the source holons the earlier run read."""
    project = served(corpus_copy, library)
    first = provenance_of(run(project, CORPUS_INTENT, focus="SYS-001"))
    git(corpus_copy, "commit", "-q", "--allow-empty", "-m", "Move main")
    later = provenance_of(run(served(corpus_copy, library), CORPUS_INTENT, focus="SYS-001"))
    _, ran, _ = ran_on_working_tree(
        capsys, corpus_copy, library, focus="SYS-001", name=CORPUS_INTENT
    )
    later += provenance_of(ran)
    assert len(set(later.subjects(PROV.wasDerivedFrom, None))) == 2
    assert not {commit for _, _, commit in commits_read(first)} & set(
        later.objects(None, MODEL.usedCommit)
    )
    mixed = record_before_0_20(first) + later
    rows = mixed.query(migration_sparql("Before (0.19.0 and earlier)")).bindings
    assert {
        tuple(row[Variable(name)] for name in ("run", "holon", "commit")) for row in rows
    } == commits_read(first)
    assert commits_read(mixed) == commits_read(later)
    mixed.update(migration_sparql("Convert one record (0.19.0 and earlier)"))
    assert set(mixed) == set(first + later)


@needs_checkout
@pytest.mark.parametrize("detached", [False, True])
def test_a_run_names_the_checked_out_branchs_source_tables_that_it_leaves_out(
    corpus_copy, library, capsys, detached
):
    pytest.importorskip("sysmlv2")
    git(corpus_copy, "checkout", "-q", "-b", "feature")
    text = (corpus_copy / CONFIGURATION_FILE).read_text(encoding="utf-8")
    table = """
[branch.feature]

[source.issues-feature]
adapter = "issues"
path = "models/profile-corpus/issues.csv"
ref = "feature"
"""
    write(corpus_copy, {CONFIGURATION_FILE: text + table})
    if detached:
        git(corpus_copy, "checkout", "-q", "--detach")
    _, ran, errors = ran_on_working_tree(
        capsys, corpus_copy, library, focus="SYS-001", name=CORPUS_INTENT
    )
    state = ran["working_tree"]
    assert (state["paired_ref"], state["sources"]) == ("refs/heads/main", CORPUS_TABLES)
    assert (state["branch"], state["left_out_sources"]) == (
        (None, []) if detached else ("refs/heads/feature", ["issues-feature"])
    )
    line = (
        "weft: did not read the source tables paired with the checked-out branch "
        "refs/heads/feature: issues-feature"
    )
    assert (line in errors) is not detached


@needs_checkout
def test_a_run_on_the_working_tree_keeps_a_closed_input_closed(corpus, library, capsys, tmp_path):
    pytest.importorskip("sysmlv2")
    top = closing(corpus, tmp_path.resolve()) / CORPUS_PATH
    status, ran, _ = ran_on_working_tree(capsys, top, library, focus="SYS-001", name=CORPUS_INTENT)
    assert (status, ran["passed"], ran["content"], ran["health"]) == (1, False, None, None)
    assert ran["denial"] == {
        "template": f"{CORPUS_BASE}holon/model/template/{CORPUS_INTENT}/source/issues-main",
        "source": source_holon(CORPUS_BASE, "issues-main"),
    }
    assert ran["working_tree"]["changed"] == [f"{CORPUS_PATH}/{CONFIGURATION_FILE}"]


@needs_checkout
def test_a_run_on_the_working_tree_reports_a_violation_by_its_path(corpus, library, capsys):
    pytest.importorskip("sysmlv2")
    status, ran, _ = ran_on_working_tree(
        capsys, corpus, library, focus="SYS-003", name=CORPUS_INTENT
    )
    _, recorded = ran_by_command(
        capsys, corpus, library, CORPUS_INTENT, "main", "--focus", "SYS-003"
    )
    assert (status, ran["content"], ran["findings"]) == (1, None, recorded["findings"])
    assert "Violation" in {finding["severity"] for finding in ran["findings"]}


@needs_checkout
def test_a_run_on_the_working_tree_refuses_a_source_file_git_does_not_track(
    corpus_copy, library, capsys
):
    pytest.importorskip("sysmlv2")
    git(corpus_copy, "rm", "-q", "--cached", "issues.csv")
    status, written, errors = commanded(
        capsys,
        corpus_copy,
        library,
        "intent",
        "run",
        CORPUS_INTENT,
        "--working-tree",
        "--focus",
        "SYS-001",
    )
    assert (status, written) == (1, "")
    path = f"{CORPUS_PATH}/issues.csv"
    assert f"source 'issues-main': git does not track {path}: run `git add -- {path}`" in errors


@needs_checkout
@pytest.mark.skipif(os.name == "nt", reason="needs symbolic links")
def test_a_run_on_the_working_tree_refuses_a_source_file_replaced_by_a_symbolic_link(
    corpus_copy, library, tmp_path
):
    pytest.importorskip("sysmlv2")
    issues = corpus_copy / "issues.csv"
    issues.rename(tmp_path / "outside.csv")
    issues.symlink_to(tmp_path / "outside.csv")
    with pytest.raises(RefError, match="symbolic link"):
        run_in_working_tree(corpus_copy, CORPUS_INTENT, "SYS-001", library=library)


@needs_checkout
def test_a_run_on_the_working_tree_reads_a_source_with_a_commit_at_that_commit(
    corpus_copy, library, capsys
):
    pytest.importorskip("sysmlv2")
    head = git(corpus_copy, "rev-parse", "HEAD")
    text = (corpus_copy / CONFIGURATION_FILE).read_text(encoding="utf-8")
    issues = 'path = "models/profile-corpus/issues.csv"\nref = "main"\n'
    write(
        corpus_copy,
        {
            CONFIGURATION_FILE: replaced(issues, f'{issues}at = "{head}"\n')(text),
            "issues.csv": "not a snapshot",
        },
    )
    status, ran, _ = ran_on_working_tree(
        capsys, corpus_copy, library, focus="SYS-001", name=CORPUS_INTENT
    )
    assert status == 0
    read = URIRef(source_holon(CORPUS_BASE, "issues-main"))
    record = provenance_of(ran)
    assert not list(record.predicate_objects(read))
    assert {(holon, commit) for _, holon, commit in commits_read(record)} == {(read, Literal(head))}
    assert ran["working_tree"]["changed"] == [f"{CORPUS_PATH}/{CONFIGURATION_FILE}"]
