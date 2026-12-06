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

VOCABULARY = Path(__file__).with_name("vocabularies") / "projection.ttl"
"""The projection vocabulary, every term labeled draft."""


class ClaimVerdict(NamedTuple):
    """The verdict sysml-toolkit's ``verify`` gives one ``satisfy`` claim."""

    claim: str
    """The ``@id`` of the claim's ``SatisfyRequirementUsage``."""
    verdict: str
    """``"satisfied"``, ``"violated"``, or ``"undecided"``."""


class Projection(NamedTuple):
    """A derived projection."""

    graph: Graph
    """The projected triples."""
    unattached: list[ClaimVerdict]
    """The verdicts attached to no claim: each one whose claim is not a
    ``proj:SatisfyClaim`` of the projection, and each of two or more verdicts
    given for one claim."""


def construct_queries() -> list[Path]:
    """Return the CONSTRUCT query files in name order."""
    return sorted(CONSTRUCTS.glob("*.rq"))


def vocabulary() -> Graph:
    """Return the projection vocabulary graph."""
    return Graph().parse(VOCABULARY, format="turtle")


def project(
    normative: Graph,
    verdicts: Iterable[ClaimVerdict],
    iris: Mapping[str, URIRef],
) -> Projection:
    """Derive the projection of one project's normative graph.

    Args:
        normative: The normative graph ``weft.normative.derive`` returns.
        verdicts: The verdict of each ``satisfy`` claim, as
            ``weft.toolkit.export`` returns them.
        iris: The IRI of each element by ``@id``, as
            ``weft.normative.element_iris`` returns them for the same elements.

    Returns:
        The graph, with each claim's verdict as ``proj:verdict``, and the
        verdicts attached to no claim.
    """
    graph = Graph()
    graph.bind("proj", PROJECTION)
    for path in construct_queries():
        graph += normative.query(path.read_text(encoding="utf-8")).graph or Graph()
    claims = set(graph.subjects(RDF.type, PROJECTION.SatisfyClaim))
    found: dict[URIRef, list[ClaimVerdict]] = {}
    unattached: list[ClaimVerdict] = []
    for verdict in verdicts:
        claim = iris.get(verdict.claim)
        if claim in claims:
            found.setdefault(claim, []).append(verdict)
        else:
            unattached.append(verdict)
    for claim, given in found.items():
        if len(given) == 1:
            graph.add((claim, PROJECTION.verdict, Literal(given[0].verdict)))
        else:
            unattached.extend(given)
    return Projection(graph, unattached)
