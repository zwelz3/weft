"""Turn a source outside the model into the graph a source holon holds.

``docs/graph-contract.md`` (Adapters) states the IRIs each adapter mints, the
triples it emits, and the range of each property. Each adapter reads one file
and returns one graph, in which each record is minted as the target of the
trace key ``kind:identifier`` that names it.
"""

from __future__ import annotations

import csv
import re
import xml.etree.ElementTree as ElementTree
from collections import defaultdict
from collections.abc import Iterable, Iterator, Mapping, Sequence
from pathlib import Path
from typing import NamedTuple

from rdflib import RDF, Graph, Literal, Namespace, URIRef

from weft.configuration import Configuration
from weft.normative import REQUIREMENT_METACLASSES, resolve_key
from weft.vocabulary import ADAPTER, TOOLKIT_PROPERTY

SYSML = Namespace("https://www.omg.org/spec/SysML/20250201/")

VOCABULARY = Path(__file__).with_name("vocabularies") / "adapter.ttl"
"""The adapter vocabulary, every term labeled draft."""

DICTIONARY_CLASSES: Mapping[str, URIRef] = {
    "command": ADAPTER.Command,
    "event": ADAPTER.Event,
    "telemetry": ADAPTER.TelemetryChannel,
}
"""The class of a dictionary entry by its ``kind`` column, which is also its key kind."""

DICTIONARY_COLUMNS = ("kind", "name", "id")
INVENTORY_COLUMNS = ("test", "requirements")
TAG_SEPARATOR = ";"

TEST_KIND = "test"
"""The key kind a test is minted under."""

COMMIT_KIND = "commit"
"""The key kind a commit is minted under."""

COMMIT = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")

OUTCOMES = ("error", "failure", "skipped")
OUTCOME_NAMES = {"error": "error", "failure": "failed", "skipped": "skipped"}
PASSED = "passed"


class AdapterError(ValueError):
    """A source file does not hold what its adapter reads."""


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


def vocabulary() -> Graph:
    """Return the adapter vocabulary graph."""
    return Graph().parse(VOCABULARY, format="turtle")


def new_graph() -> Graph:
    """Return an empty graph with the adapter vocabulary's prefix bound."""
    graph = Graph()
    graph.bind("adp", ADAPTER)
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


def rows(path: Path, columns: Sequence[str]) -> Iterator[tuple[int, dict[str, str]]]:
    """Yield each data row of a CSV file with its line number, a missing value as ``""``.

    Raises:
        AdapterError: The header lacks one of ``columns``.
    """
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        missing = [column for column in columns if column not in (reader.fieldnames or [])]
        if missing:
            raise AdapterError(f"{path}: the header has no column {', '.join(missing)}")
        for row in reader:
            yield reader.line_num, {column: row[column] or "" for column in columns}


def refuse_repeated(graph: Graph, record: URIRef, where: str) -> None:
    """Refuse a record the graph already holds.

    Raises:
        AdapterError: ``record`` is already a subject of ``graph``.
    """
    if (record, None, None) in graph:
        raise AdapterError(f"{where} repeats the record {record}")


def read_dictionary(path: Path, normative: Graph, configuration: Configuration) -> SourceGraph:
    """Read an F Prime dictionary table into the graph of its source holon.

    Each row is an entry named ``{component instance}.{entry name}``. It is
    minted as the target of the key ``{kind}:{name}`` and linked by
    ``adp:definedBy`` to the part usage of ``normative`` whose declared short
    name is the component instance.

    Args:
        path: A CSV file with the columns ``kind`` (``command``, ``event``, or
            ``telemetry``), ``name``, and ``id``.
        normative: The model's normative graph.
        configuration: The project's configuration, which gives each kind's base.

    Returns:
        The graph, and each component instance that names no part usage or several.

    Raises:
        AdapterError: The table lacks a column, or a row has another kind, a name
            without a component instance, an ``id`` that is not an integer, or
            the kind and name of an earlier row.
        weft.configuration.ConfigurationError: A kind has no configured base.
    """
    components = short_named(normative, ["PartUsage"])
    source = SourceGraph(new_graph(), [])
    for line, row in rows(path, DICTIONARY_COLUMNS):
        where = f"{path}:{line}"
        kind, name = row["kind"], row["name"]
        if kind not in DICTIONARY_CLASSES:
            raise AdapterError(
                f"{where} has the kind {kind!r}, not one of {sorted(DICTIONARY_CLASSES)}"
            )
        instance, _, entry = name.rpartition(".")
        if not (instance and entry):
            raise AdapterError(f"{where} names {name!r}, which has no component instance")
        try:
            identifier = int(row["id"])
        except ValueError:
            raise AdapterError(
                f"{where} has the id {row['id']!r}, which is not an integer"
            ) from None
        record = resolve_key(f"{kind}:{name}", configuration, where)
        refuse_repeated(source.graph, record, where)
        source.graph.add((record, RDF.type, DICTIONARY_CLASSES[kind]))
        source.graph.add((record, ADAPTER.name, Literal(name)))
        source.graph.add((record, ADAPTER.identifier, Literal(identifier)))
        link(source, record, ADAPTER.definedBy, instance, components)
    return source


def read_test_inventory(path: Path, normative: Graph, configuration: Configuration) -> SourceGraph:
    """Read a test inventory into the graph of its source holon.

    Each row is a test, minted as the target of the key ``test:{test}`` and
    linked by ``adp:taggedWith`` to the requirement of ``normative`` whose
    declared short name is each identifier the row tags it with.

    Args:
        path: A CSV file with the columns ``test`` and ``requirements``, which
            holds requirement identifiers separated by ``;``.
        normative: The model's normative graph.
        configuration: The project's configuration, which gives the ``test`` base.

    Returns:
        The graph, and each identifier that names no requirement or several.

    Raises:
        AdapterError: The table lacks a column, or a row names no test or the
            test of an earlier row.
        weft.configuration.ConfigurationError: The ``test`` kind has no configured base.
    """
    requirements = short_named(normative, REQUIREMENT_METACLASSES)
    source = SourceGraph(new_graph(), [])
    for line, row in rows(path, INVENTORY_COLUMNS):
        where = f"{path}:{line}"
        test = row["test"]
        if not test:
            raise AdapterError(f"{where} names no test")
        record = resolve_key(f"{TEST_KIND}:{test}", configuration, where)
        refuse_repeated(source.graph, record, where)
        source.graph.add((record, RDF.type, ADAPTER.Test))
        source.graph.add((record, ADAPTER.name, Literal(test)))
        tags = (tag.strip() for tag in row["requirements"].split(TAG_SEPARATOR))
        for tag in filter(None, tags):
            link(source, record, ADAPTER.taggedWith, tag, requirements)
    return source


def outcome(case: ElementTree.Element) -> str:
    """Return a JUnit test case's outcome from its error, failure, or skipped child, in that order.

    A test case with none of them passed.
    """
    for tag in OUTCOMES:
        if case.find(tag) is not None:
            return OUTCOME_NAMES[tag]
    return PASSED


def read_test_results(path: Path, commit: str, configuration: Configuration) -> Graph:
    """Read a JUnit XML test report into the graph of its source holon.

    Each ``testcase`` is a test identified as ``{classname}.{name}``, or
    ``{name}`` without a class name, minted as the target of the key
    ``test:{identifier}``. The test carries its outcome and is linked by
    ``adp:ranAt`` to the commit, minted as the target of ``commit:{commit}``.

    Args:
        path: A JUnit XML report of one run.
        commit: The full hash of the commit the run tested; JUnit XML records none.
        configuration: The project's configuration, which gives the ``test`` and
            ``commit`` bases.

    Returns:
        The graph.

    Raises:
        AdapterError: The commit is not a full lowercase hexadecimal hash, the
            report is not well-formed XML, or a test case has no name or the
            identifier of an earlier one.
        weft.configuration.ConfigurationError: The ``test`` or ``commit`` kind has
            no configured base.
    """
    if not COMMIT.fullmatch(commit):
        raise AdapterError(f"{commit!r} is not the full lowercase hash of a commit")
    try:
        report = ElementTree.parse(path).getroot()
    except ElementTree.ParseError as error:
        raise AdapterError(f"{path}: {error}") from error
    graph = new_graph()
    ran_at = resolve_key(f"{COMMIT_KIND}:{commit}", configuration, str(path))
    graph.add((ran_at, RDF.type, ADAPTER.Commit))
    for case in report.iter("testcase"):
        name, classname = case.get("name"), case.get("classname")
        if not name:
            raise AdapterError(f"{path} has a test case with no name")
        test = f"{classname}.{name}" if classname else name
        record = resolve_key(f"{TEST_KIND}:{test}", configuration, str(path))
        refuse_repeated(graph, record, str(path))
        graph.add((record, RDF.type, ADAPTER.Test))
        graph.add((record, ADAPTER.name, Literal(test)))
        graph.add((record, ADAPTER.outcome, Literal(outcome(case))))
        graph.add((record, ADAPTER.ranAt, ran_at))
    return graph
