"""Derive the projection, the normative graph restated in the thread's vocabulary.

``docs/graph-contract.md`` (Projection vocabulary) states the terms, their
ranges, and the normative-graph pattern each derives from, and which terms the
report graph holds (decision 0016).
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from functools import cache
from pathlib import Path
from typing import NamedTuple

from rdflib import Graph, Literal, URIRef, Variable
from rdflib.plugins.sparql import prepareQuery
from rdflib.plugins.sparql.sparql import Query

from weft.vocabulary import OSLC_QM, OSLC_RM, PROFILE_PROPERTY, PROJECTION

CONSTRUCTS = Path(__file__).with_name("construct")
"""The directory of CONSTRUCT queries, one ``.rq`` file per term group."""

REPORT_CONSTRUCTS = CONSTRUCTS / "report"
"""The directory of the report graph's CONSTRUCT queries, one ``.rq`` file per term group."""

CLAIMS = CONSTRUCTS / "satisfy.rq"
"""The query that mints each ``proj:SatisfyClaim`` from a ``satisfy`` usage."""

TEMPLATE = re.compile(r"CONSTRUCT\s*\{[^{}]*\}\s*WHERE")
"""A CONSTRUCT query's template, up to its WHERE keyword."""

VOCABULARY = Path(__file__).with_name("vocabularies") / "projection.ttl"
"""The projection vocabulary, every term labeled draft."""


class ClaimVerdict(NamedTuple):
    """The verdict sysml-toolkit's ``verify`` gives one ``satisfy`` usage."""

    usage: str
    """The usage's ``@id``."""
    verdict: str
    """``"satisfied"``, ``"violated"``, or ``"undecided"``."""


class Projection(NamedTuple):
    """A derived projection."""

    graph: Graph
    """The projected triples."""
    report: Graph
    """The report graph: the triples of the report terms (decision 0016)."""
    unattached: list[ClaimVerdict]
    """The verdicts attached to no claim: each one whose ``satisfy`` usage
    projects to no ``proj:SatisfyClaim``, and every verdict for a claim whose
    usages were given different verdicts."""


def construct_queries() -> list[Path]:
    """Return the CONSTRUCT query files of the projection graph in name order."""
    return sorted(CONSTRUCTS.glob("*.rq"))


def report_queries() -> list[Path]:
    """Return the CONSTRUCT query files of the report graph in name order."""
    return sorted(REPORT_CONSTRUCTS.glob("*.rq"))


def vocabulary() -> Graph:
    """Return the projection vocabulary graph."""
    return Graph().parse(VOCABULARY, format="turtle")


@cache
def prepared(path: Path) -> Query:
    """Return the query in ``path``, parsed once per process."""
    return prepareQuery(path.read_text(encoding="utf-8"))


@cache
def claim_selection() -> Query:
    """Return ``satisfy.rq`` with its CONSTRUCT template replaced by ``SELECT ?usage ?claim``.

    Raises:
        ValueError: ``satisfy.rq`` does not have exactly one CONSTRUCT template.
    """
    select, replaced = TEMPLATE.subn(
        "SELECT ?usage ?claim WHERE", CLAIMS.read_text(encoding="utf-8")
    )
    if replaced != 1:
        raise ValueError(f"{CLAIMS.name} has no single CONSTRUCT template")
    return prepareQuery(select)


def claims_by_usage(normative: Graph, base: str) -> dict[URIRef, URIRef]:
    """Return the ``proj:SatisfyClaim`` each ``satisfy`` usage of ``normative`` projects to.

    The usages are those the WHERE clause of ``satisfy.rq`` matches, so a negated
    usage has no entry. Not safe to call from more than one thread at a time,
    because the parsed query is shared within the process.

    Raises:
        ValueError: ``satisfy.rq`` does not have exactly one CONSTRUCT template.
    """
    claims: dict[URIRef, URIRef] = {}
    selection = claim_selection()
    for binding in normative.query(selection, initBindings={"base": Literal(base)}).bindings:
        usage, claim = binding.get(Variable("usage")), binding.get(Variable("claim"))
        if isinstance(usage, URIRef) and isinstance(claim, URIRef):
            claims[usage] = claim
    return claims


def constructed(normative: Graph, queries: Iterable[Path], base: str) -> Graph:
    """Return the union of the graphs ``queries`` construct from ``normative``.

    Each query runs with ``?base`` bound to ``base``.

    Not safe to call from more than one thread at a time, because the parsed
    queries are shared within the process.
    """
    graph = Graph()
    graph.bind("proj", PROJECTION)
    for path in queries:
        graph += (
            normative.query(prepared(path), initBindings={"base": Literal(base)}).graph or Graph()
        )
    return graph


def project(
    normative: Graph,
    verdicts: Iterable[ClaimVerdict],
    iris: Mapping[str, URIRef],
    base: str,
) -> Projection:
    """Derive the projection of one project's normative graph.

    Args:
        normative: The normative graph ``weft.normative.derive`` returns.
        verdicts: The verdict of each ``satisfy`` usage, as
            ``weft.toolkit.export`` returns them.
        iris: The IRI of each element by ``@id``, as
            ``weft.normative.element_iris`` returns them for the same elements.
        base: The project's base, under which each claim is minted.

    Returns:
        The projection graph, with each claim's verdict as ``proj:verdict``;
        the report graph; and the verdicts attached to no claim.

    Not safe to call from more than one thread at a time, because the parsed
    queries are shared within the process.
    """
    graph = constructed(normative, construct_queries(), base)
    report = constructed(normative, report_queries(), base)
    report.bind("oslc_rm", OSLC_RM)
    report.bind("oslc_qm", OSLC_QM)
    report.bind("wp", PROFILE_PROPERTY)
    claims = claims_by_usage(normative, base)
    found: dict[URIRef, list[ClaimVerdict]] = {}
    unattached: list[ClaimVerdict] = []
    for verdict in verdicts:
        usage = iris.get(verdict.usage)
        claim = claims.get(usage) if usage else None
        if claim is None:
            unattached.append(verdict)
        else:
            found.setdefault(claim, []).append(verdict)
    for claim, given in found.items():
        if len({verdict.verdict for verdict in given}) == 1:
            graph.add((claim, PROJECTION.verdict, Literal(given[0].verdict)))
        else:
            unattached.extend(given)
    return Projection(graph, report, unattached)
