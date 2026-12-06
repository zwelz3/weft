"""Derive the projection, the normative graph restated in the thread's vocabulary.

``docs/graph-contract.md`` (Projection vocabulary) states the terms, their
ranges, and the normative-graph pattern each derives from.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import NamedTuple

from rdflib import RDF, Graph, Literal, URIRef

from weft.vocabulary import PROJECTION

CONSTRUCTS = Path(__file__).with_name("construct")
"""The directory of CONSTRUCT queries, one ``.rq`` file per term group."""

CLAIMS = CONSTRUCTS / "satisfy.rq"
"""The query that mints each ``proj:SatisfyClaim`` from a ``satisfy`` usage."""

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
    unattached: list[ClaimVerdict]
    """The verdicts attached to no claim: each one whose ``satisfy`` usage
    projects to no ``proj:SatisfyClaim``, and every verdict for a claim whose
    usages were given different verdicts."""


def construct_queries() -> list[Path]:
    """Return the CONSTRUCT query files in name order."""
    return sorted(CONSTRUCTS.glob("*.rq"))


def vocabulary() -> Graph:
    """Return the projection vocabulary graph."""
    return Graph().parse(VOCABULARY, format="turtle")


def claim_of(normative: Graph, usage: URIRef, base: str) -> URIRef | None:
    """Return the ``proj:SatisfyClaim`` that a ``satisfy`` usage projects to.

    Returns:
        The claim's IRI, or ``None`` when the usage is negated or is not a
        ``satisfy`` usage of ``normative``.
    """
    claims = normative.query(
        CLAIMS.read_text(encoding="utf-8"),
        initBindings={"base": Literal(base), "usage": usage},
    ).graph
    claim = claims.value(None, RDF.type, PROJECTION.SatisfyClaim) if claims else None
    return claim if isinstance(claim, URIRef) else None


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
        The graph, with each claim's verdict as ``proj:verdict``, and the
        verdicts attached to no claim.
    """
    graph = Graph()
    graph.bind("proj", PROJECTION)
    for path in construct_queries():
        graph += (
            normative.query(
                path.read_text(encoding="utf-8"), initBindings={"base": Literal(base)}
            ).graph
            or Graph()
        )
    found: dict[URIRef, list[ClaimVerdict]] = {}
    unattached: list[ClaimVerdict] = []
    for verdict in verdicts:
        usage = iris.get(verdict.usage)
        claim = claim_of(normative, usage, base) if usage else None
        if claim is None:
            unattached.append(verdict)
        else:
            found.setdefault(claim, []).append(verdict)
    for claim, given in found.items():
        if len({verdict.verdict for verdict in given}) == 1:
            graph.add((claim, PROJECTION.verdict, Literal(given[0].verdict)))
        else:
            unattached.extend(given)
    return Projection(graph, unattached)
