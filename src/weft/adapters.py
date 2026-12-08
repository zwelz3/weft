"""Turn a source outside the model into the graph a source holon holds.

``docs/graph-contract.md`` (Adapters) states the IRIs each adapter mints, the
triples it emits, and the range of each property. Each adapter reads one file,
from a path or as a :class:`Document` read from git, and returns one graph, in
which each record is minted as the target of the trace key ``kind:identifier``
that names it.
"""

from __future__ import annotations

import csv
import io
import re
import xml.etree.ElementTree as ElementTree
from collections import defaultdict
from collections.abc import Iterable, Iterator, Mapping, Sequence
from pathlib import Path
from typing import NamedTuple

from rdflib import RDF, Graph, Literal, Namespace, URIRef

from weft.configuration import Configuration
from weft.normative import REQUIREMENT_METACLASSES, resolve_key
from weft.vocabulary import DICTIONARY, TEST, TOOLKIT_PROPERTY

SYSML = Namespace("https://www.omg.org/spec/SysML/20250201/")

VOCABULARIES: Mapping[str, Path] = {
    str(DICTIONARY): Path(__file__).with_name("vocabularies") / "dictionary.ttl",
    str(TEST): Path(__file__).with_name("vocabularies") / "test.ttl",
}
"""The file declaring each adapter vocabulary, by namespace; every term is labeled draft."""

PREFIXES: Mapping[str, Namespace] = {"dict": DICTIONARY, "tst": TEST}
"""The prefix each adapter vocabulary is bound to."""

DICTIONARY_CLASSES: Mapping[str, URIRef] = {
    "command": DICTIONARY.Command,
    "event": DICTIONARY.Event,
    "telemetry": DICTIONARY.TelemetryChannel,
}
"""The class of a dictionary entry by its ``kind`` column, which is also its key kind."""

DICTIONARY_COLUMNS = ("kind", "name", "id")
INVENTORY_COLUMNS = ("test", "requirements")
TAG_SEPARATOR = ";"
DIGITS = re.compile(r"[0-9]+")

TEST_KIND = "test"
"""The key kind a test is minted under."""

COMMIT_KIND = "commit"
"""The key kind a commit is minted under."""

COMMIT = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
REPORT_ROOTS = ("testsuites", "testsuite")
TEST_CASE = "testcase"

FAILED_CHILDREN = (("error", "error"), ("failure", "failed"))
SKIPPED_CHILD = "skipped"
NOT_RUN_STATUS = "notrun"
NOT_RUN_RESULTS = frozenset({"suppressed", "skipped"})
SKIPPED = "skipped"
PASSED = "passed"


class AdapterError(ValueError):
    """A source file does not hold what its adapter reads."""


class Document(NamedTuple):
    """The contents of a file an adapter reads, with the name its errors give the file."""

    name: str
    """The file's name in error messages, such as ``{commit}:{path}``."""
    data: bytes
    """The file's contents."""


def document(source: Path | Document) -> Document:
    """Return ``source`` as a :class:`Document`, reading it when it is a path.

    Raises:
        OSError: The file cannot be read.
    """
    return source if isinstance(source, Document) else Document(str(source), source.read_bytes())


class UnresolvedKey(NamedTuple):
    """A key in a source file that names no element of the model, or several."""

    record: URIRef
    """The record that would link to the element."""
    key: str
    """The key as the source file holds it."""
    matches: tuple[URIRef, ...]
    """The elements the key names: none, or more than one."""


class SourceGraph(NamedTuple):
    """The graph an adapter writes, and the keys it could not resolve."""

    graph: Graph
    """The source holon's triples."""
    unresolved: list[UnresolvedKey]
    """Each key that names no element of the model or several, in file order;
    the graph holds no link for it."""


def vocabulary(namespace: Namespace) -> Graph:
    """Return the vocabulary graph of one adapter namespace, ``DICTIONARY`` or ``TEST``."""
    return Graph().parse(VOCABULARIES[str(namespace)], format="turtle")


def new_graph(prefix: str) -> Graph:
    """Return an empty graph with one adapter vocabulary's prefix bound."""
    graph = Graph()
    graph.bind(prefix, PREFIXES[prefix])
    return graph


def short_named(normative: Graph, metaclasses: Iterable[str]) -> dict[str, list[URIRef]]:
    """Return the elements of the given metaclasses by declared short name."""
    found: dict[str, list[URIRef]] = defaultdict(list)
    for metaclass in sorted(metaclasses):
        for element in normative.subjects(RDF.type, SYSML[metaclass]):
            for name in normative.objects(element, TOOLKIT_PROPERTY.declaredShortName):
                if isinstance(element, URIRef):
                    found[str(name)].append(element)
    return found


def link(
    source: SourceGraph,
    record: URIRef,
    predicate: URIRef,
    key: str,
    elements: Mapping[str, Sequence[URIRef]],
) -> None:
    """Link ``record`` to the one element ``key`` names, or report the key."""
    matches = tuple(sorted(elements.get(key, ())))
    if len(matches) == 1:
        source.graph.add((record, predicate, matches[0]))
    else:
        source.unresolved.append(UnresolvedKey(record, key, matches))


def rows(table: Document, columns: Sequence[str]) -> Iterator[tuple[int, dict[str, str]]]:
    """Yield each data row of a CSV file with its line number.

    The file is read as UTF-8 with an optional byte order mark. Each header
    and value is stripped of surrounding whitespace, and a missing value is ``""``.

    Raises:
        AdapterError: The file is not UTF-8, its header lacks one of ``columns``
            or names one of them more than once, or it holds no data row.
    """
    path = table.name
    try:
        text = table.data.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise AdapterError(f"{path} is not UTF-8") from error
    reader = csv.DictReader(io.StringIO(text, newline=""))
    header = [column.strip() for column in reader.fieldnames or []]
    missing = [column for column in columns if column not in header]
    if missing:
        raise AdapterError(f"{path}: the header has no column {', '.join(missing)}")
    repeated = [column for column in columns if header.count(column) > 1]
    if repeated:
        raise AdapterError(
            f"{path}: the header names the column {', '.join(repeated)} more than once"
        )
    reader.fieldnames = header
    empty = True
    for row in reader:
        empty = False
        yield reader.line_num, {column: (row[column] or "").strip() for column in columns}
    if empty:
        raise AdapterError(f"{path} holds no data row")


def refuse_repeated(graph: Graph, record: URIRef, where: str) -> None:
    """Refuse a record the graph already holds.

    Raises:
        AdapterError: ``record`` is already a subject of ``graph``.
    """
    if (record, None, None) in graph:
        raise AdapterError(f"{where} repeats the record {record}")


def read_dictionary(
    path: Path | Document, normative: Graph, configuration: Configuration
) -> SourceGraph:
    """Read an F Prime dictionary table into the graph of its source holon.

    Each row is an entry named ``{component instance}.{entry name}``. It is
    minted as the target of the key ``{kind}:{name}`` and linked by
    ``dict:definedBy`` to the part usage of ``normative`` whose declared short
    name is the component instance.

    Args:
        path: A CSV file, or its contents, with the columns ``kind``
            (``command``, ``event``, or ``telemetry``), ``name``, and ``id``.
        normative: The model's normative graph.
        configuration: The project's configuration, which gives each kind's base.

    Returns:
        The graph, and each component instance that names no part usage or several.

    Raises:
        AdapterError: The table is not UTF-8, lacks a column or names one more
            than once, or holds no data row; or a row has another kind, a name
            without a component instance, an ``id`` that is not a string of
            ASCII digits, or the kind and name of an earlier row.
        weft.configuration.ConfigurationError: A kind has no configured base.
        OSError: The file cannot be read.
    """
    table = document(path)
    components = short_named(normative, ["PartUsage"])
    source = SourceGraph(new_graph("dict"), [])
    for line, row in rows(table, DICTIONARY_COLUMNS):
        where = f"{table.name}:{line}"
        kind, name, identifier = row["kind"], row["name"], row["id"]
        if kind not in DICTIONARY_CLASSES:
            raise AdapterError(
                f"{where} has the kind {kind!r}, not one of {sorted(DICTIONARY_CLASSES)}"
            )
        instance, _, entry = name.rpartition(".")
        if not (instance and entry):
            raise AdapterError(f"{where} names {name!r}, which has no component instance")
        if not DIGITS.fullmatch(identifier):
            raise AdapterError(f"{where} has the id {identifier!r}, which is not ASCII digits")
        record = resolve_key(f"{kind}:{name}", configuration, where)
        refuse_repeated(source.graph, record, where)
        source.graph.add((record, RDF.type, DICTIONARY_CLASSES[kind]))
        source.graph.add((record, DICTIONARY.name, Literal(name)))
        source.graph.add((record, DICTIONARY.identifier, Literal(int(identifier))))
        link(source, record, DICTIONARY.definedBy, instance, components)
    return source


def read_test_inventory(
    path: Path | Document, normative: Graph, configuration: Configuration
) -> SourceGraph:
    """Read a test inventory into the graph of its source holon.

    Each row is a test, minted as the target of the key ``test:{test}`` and
    linked by ``tst:taggedWith`` to the requirement of ``normative`` whose
    declared short name is each identifier the row tags it with.

    Args:
        path: A CSV file, or its contents, with the columns ``test`` and
            ``requirements``, which holds requirement identifiers separated by ``;``.
        normative: The model's normative graph.
        configuration: The project's configuration, which gives the ``test`` base.

    Returns:
        The graph, and each identifier that names no requirement or several.

    Raises:
        AdapterError: The table is not UTF-8, lacks a column or names one more
            than once, or holds no data row; or a row names no test or the test
            of an earlier row.
        weft.configuration.ConfigurationError: The ``test`` kind has no configured base.
        OSError: The file cannot be read.
    """
    table = document(path)
    requirements = short_named(normative, REQUIREMENT_METACLASSES)
    source = SourceGraph(new_graph("tst"), [])
    for line, row in rows(table, INVENTORY_COLUMNS):
        where = f"{table.name}:{line}"
        test = row["test"]
        if not test:
            raise AdapterError(f"{where} names no test")
        record = resolve_key(f"{TEST_KIND}:{test}", configuration, where)
        refuse_repeated(source.graph, record, where)
        source.graph.add((record, RDF.type, TEST.Test))
        source.graph.add((record, TEST.name, Literal(test)))
        tags = (tag.strip() for tag in row["requirements"].split(TAG_SEPARATOR))
        for tag in filter(None, tags):
            link(source, record, TEST.taggedWith, tag, requirements)
    return source


def outcome(case: ElementTree.Element) -> str:
    """Return a JUnit test case's outcome.

    The outcome is ``"error"`` with an ``error`` child, otherwise ``"failed"``
    with a ``failure`` child, otherwise ``"skipped"`` with a ``skipped`` child,
    a ``status`` of ``notrun``, or a ``result`` of ``suppressed`` or
    ``skipped`` (GoogleTest's attributes), and otherwise ``"passed"``.
    """
    for tag, name in FAILED_CHILDREN:
        if case.find(tag) is not None:
            return name
    if (
        case.find(SKIPPED_CHILD) is not None
        or case.get("status") == NOT_RUN_STATUS
        or case.get("result") in NOT_RUN_RESULTS
    ):
        return SKIPPED
    return PASSED


def read_test_results(path: Path | Document, commit: str, configuration: Configuration) -> Graph:
    """Read a JUnit XML test report into the graph of its source holon.

    Each ``testcase`` is a test identified as ``{classname}.{name}``, or
    ``{name}`` without a class name, each stripped of surrounding whitespace,
    and minted as the target of the key ``test:{identifier}``. The test
    carries its outcome and is linked by ``tst:ranAt`` to the commit, minted
    as the target of ``commit:{commit}``.

    Args:
        path: A JUnit XML report of one run, or its contents.
        commit: The full hash of the commit the run tested; JUnit XML records none.
        configuration: The project's configuration, which gives the ``test`` and
            ``commit`` bases.

    Returns:
        The graph.

    Raises:
        AdapterError: The commit is not a full lowercase hexadecimal hash; the
            report is not well-formed XML, its root is not an unqualified
            ``testsuites`` or ``testsuite``, or it holds no test case; or a test
            case has no name or the identifier of an earlier one.
        weft.configuration.ConfigurationError: The ``test`` or ``commit`` kind has
            no configured base.
        OSError: The file cannot be read.
    """
    if not COMMIT.fullmatch(commit):
        raise AdapterError(f"{commit!r} is not the full lowercase hash of a commit")
    xml = document(path)
    where = xml.name
    try:
        report = ElementTree.parse(io.BytesIO(xml.data)).getroot()
    except ElementTree.ParseError as error:
        raise AdapterError(f"{where}: {error}") from error
    if report.tag not in REPORT_ROOTS:
        raise AdapterError(f"{where} has the root {report.tag!r}, not one of {list(REPORT_ROOTS)}")
    graph = new_graph("tst")
    ran_at = resolve_key(f"{COMMIT_KIND}:{commit}", configuration, where)
    graph.add((ran_at, RDF.type, TEST.Commit))
    cases = 0
    for case in report.iter(TEST_CASE):
        name, classname = (case.get("name") or "").strip(), (case.get("classname") or "").strip()
        if not name:
            raise AdapterError(f"{where} has a test case with no name")
        test = f"{classname}.{name}" if classname else name
        record = resolve_key(f"{TEST_KIND}:{test}", configuration, where)
        refuse_repeated(graph, record, where)
        graph.add((record, RDF.type, TEST.Test))
        graph.add((record, TEST.name, Literal(test)))
        graph.add((record, TEST.outcome, Literal(outcome(case))))
        graph.add((record, TEST.ranAt, ran_at))
        cases += 1
    if not cases:
        raise AdapterError(f"{where} holds no test case")
    return graph
