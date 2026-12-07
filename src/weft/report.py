"""Render the traceability matrix and the gap analysis of one ref, and compare two refs.

A report reads the version holon of one recorded ref (its normative graph and
its projection) and the interior of each source holon the model holon pairs
with that ref by ``mdl:resolvedAgainst``, and runs the SELECT queries in
``src/weft/queries/`` over the union of those graphs (R8.1, R8.2). A source
holon with no pairing, such as a test report, is not read. A report reads
graphs and emits no triple. ``queries/README.md`` states each column and each
gap kind with the query that answers it.

The comparison matches rows by the requirement's IRI and gaps by their kind
and the IRIs they name. A requirement is minted from its short name, so its
IRI is the same on every ref; a satisfying element whose toolkit identifier
changes between two refs is reported as one value removed and one added.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any, NamedTuple

from holonic import HolonicDataset
from rdflib import Graph, URIRef, Variable
from rdflib.term import Node

from weft.configuration import RecordedRef
from weft.holons import model_holon, version_holon
from weft.projection import prepared
from weft.vocabulary import DICTIONARY, MODEL, TEST, TOOLKIT_PROPERTY

QUERIES = Path(__file__).with_name("queries")
"""The directory of the reports' SELECT queries, one ``.rq`` file per question."""

LABELS = (
    TOOLKIT_PROPERTY.declaredShortName,
    TOOLKIT_PROPERTY.qualifiedName,
    TOOLKIT_PROPERTY.declaredName,
    TEST.name,
    DICTIONARY.name,
)
"""The properties a node is labeled by, in order of preference; a node with none is
labeled by its IRI."""


def report_queries() -> list[Path]:
    """Return the report query files in name order."""
    return sorted(QUERIES.glob("*.rq"))


class GapKind(NamedTuple):
    """A kind of gap the gap analysis lists."""

    name: str
    """The kind's identifier."""
    title: str
    """The heading the kind is rendered under."""
    query: str
    """The query file that selects the kind's entries."""


GAP_KINDS = (
    GapKind(
        "unsatisfied", "Requirements with no satisfying element", "unsatisfied-requirements.rq"
    ),
    GapKind("unverified", "Requirements with no verification case", "unverified-requirements.rq"),
    GapKind("untracked", "Requirements with no issue", "requirements-without-issue.rq"),
    GapKind(
        "unconcerned-component",
        "Components no requirement concerns",
        "orphan-components.rq",
    ),
    GapKind(
        "derived-without-original",
        "Derived requirements with no original",
        "derived-requirements-without-original.rq",
    ),
    GapKind("violated-claim", "Satisfy claims verify reports as violated", "violated-claims.rq"),
)
"""The gap kinds of R8.2 that the gap analysis computes, in the order it lists them."""

NOT_COMPUTED = (
    "Issue keys in the model that resolve to no synchronized issue are not listed, "
    "because no source holon holds synchronized issues (R5.4)."
)
"""The gap kind of R8.2 the gap analysis does not compute, and why."""


class Labeled(NamedTuple):
    """A node of the graph and the text it is rendered as."""

    iri: str
    """The node's IRI."""
    label: str
    """The node's label (``LABELS``)."""


class Claim(NamedTuple):
    """An element that satisfies a requirement, and the claim's verdict."""

    element: Labeled
    """The satisfying element."""
    verdict: str | None
    """``proj:verdict`` of the claim, or ``None`` when the claim has none."""


class Link(NamedTuple):
    """An issue, commit, or test a requirement links to."""

    target: Labeled
    """The issue, commit, or test."""
    basis: str
    """``trackedBy``, ``implementedBy``, or ``validatedBy`` for a trace link of the
    model, or ``tag`` for a test a test inventory tags with the requirement."""


class Entry(NamedTuple):
    """A dictionary entry that an element satisfying a requirement defines."""

    entry: Labeled
    """The entry, labeled by its ``dict:name``."""
    kind: str
    """``command``, ``event``, or ``telemetry``."""
    element: Labeled
    """The satisfying element that defines the entry."""


class Row(NamedTuple):
    """One row of the traceability matrix, each column sorted."""

    requirement: Labeled
    """The requirement, labeled by its short name."""
    name: str | None
    """The requirement's declared name."""
    methods: tuple[str, ...]
    """The verification methods stated on the requirement or its definition."""
    parents: tuple[Labeled, ...]
    """The requirements that own it."""
    derived: tuple[Labeled, ...]
    """The requirements derived from it."""
    satisfied_by: tuple[Claim, ...]
    """The elements that satisfy it, with each claim's verdict."""
    verification_cases: tuple[Labeled, ...]
    """The verification cases that verify it."""
    issues: tuple[Link, ...]
    """The issues that track it."""
    commits: tuple[Link, ...]
    """The commits that implement it."""
    tests: tuple[Link, ...]
    """The tests that validate it or are tagged with it."""
    dictionary: tuple[Entry, ...]
    """The dictionary entries its satisfying elements define."""


COLUMNS: Mapping[str, str] = {
    "name": "Name",
    "methods": "Method",
    "parents": "Parent",
    "derived": "Derived",
    "satisfied_by": "Satisfied by (verdict)",
    "verification_cases": "Verification cases",
    "issues": "Issues",
    "commits": "Commits",
    "tests": "Tests",
    "dictionary": "Dictionary rows",
}
"""The heading of each column of a row after the requirement, in rendering order."""


class Gap(NamedTuple):
    """One entry of the gap analysis."""

    kind: str
    """The name of its ``GapKind``."""
    subject: Labeled
    """The requirement or component the entry is about."""
    element: Labeled | None = None
    """The satisfying element of a violated claim, and ``None`` for every other kind."""


class Report(NamedTuple):
    """The traceability matrix and the gap analysis of one ref."""

    ref: str
    """The ref's full name."""
    commit: str
    """The commit the ref resolved to."""
    sources: tuple[str, ...]
    """The names of the source holons read with the ref."""
    rows: tuple[Row, ...]
    """One row per requirement, by short name."""
    gaps: tuple[Gap, ...]
    """The gaps, by kind in ``GAP_KINDS`` order and then by label."""


class Change(NamedTuple):
    """How one column of a requirement's row differs between two refs."""

    column: str
    """The column's key in ``COLUMNS``."""
    added: tuple[str, ...]
    """The rendered values only the second ref's row has."""
    removed: tuple[str, ...]
    """The rendered values only the first ref's row has."""


class ChangedRow(NamedTuple):
    """A requirement both refs have a row for, and how the rows differ."""

    requirement: Labeled
    """The requirement."""
    changes: tuple[Change, ...]
    """One change per column that differs, in ``COLUMNS`` order."""


class Comparison(NamedTuple):
    """What differs between the reports of two refs."""

    base: Report
    """The report compared from."""
    other: Report
    """The report compared to."""
    added: tuple[Row, ...]
    """The rows of requirements only ``other`` has."""
    removed: tuple[Row, ...]
    """The rows of requirements only ``base`` has."""
    changed: tuple[ChangedRow, ...]
    """The requirements whose rows differ."""
    opened: tuple[Gap, ...]
    """The gaps only ``other`` has."""
    closed: tuple[Gap, ...]
    """The gaps only ``base`` has."""


def select(graph: Graph, query: str) -> list[dict[str, Node]]:
    """Return the solutions of the query file ``query`` of ``QUERIES`` over ``graph``.

    Each solution maps a bound variable's name to its value; an unbound
    variable has no key. Not safe to call from more than one thread at a time,
    because the parsed queries are shared within the process.
    """
    return [
        {str(name): value for name, value in solution.items() if isinstance(name, Variable)}
        for solution in graph.query(prepared(QUERIES / query)).bindings
    ]


def label(graph: Graph, node: Node) -> Labeled:
    """Return ``node`` with its label in ``graph``."""
    for predicate in LABELS:
        value = graph.value(node, predicate)
        if value is not None:
            return Labeled(str(node), str(value))
    return Labeled(str(node), str(node))


def text(value: Node | None) -> str | None:
    """Return a bound literal's lexical form, or ``None`` for an unbound variable."""
    return None if value is None else str(value)


def iris(value: Any) -> Iterable[str]:
    """Yield the IRIs of the nodes ``value`` names, in field order."""
    if isinstance(value, Labeled):
        yield value.iri
    elif isinstance(value, tuple):
        for item in value:
            yield from iris(item)


def gap_text(gap: Gap) -> str:
    """Return the text a gap is rendered as."""
    if gap.element is None:
        return gap.subject.label
    return f"{gap.subject.label} by {gap.element.label}"


def cell_value(value: Any) -> str:
    """Return the text one value of a row's column is rendered as."""
    if isinstance(value, Labeled):
        return value.label
    if isinstance(value, Claim):
        return f"{value.element.label} ({value.verdict or 'no verdict'})"
    if isinstance(value, Link):
        return f"{value.target.label} ({value.basis})"
    if isinstance(value, Entry):
        return f"{value.entry.label} ({value.kind})"
    if isinstance(value, Gap):
        return gap_text(value)
    return str(value)


def sort_key(value: Any) -> tuple[str, ...]:
    """Return the key a column's values are sorted by: their rendered text, then their IRIs."""
    return (cell_value(value), *iris(value))


def matrix(graph: Graph) -> tuple[Row, ...]:
    """Return the traceability matrix of the union of a ref's graphs (R8.1).

    Args:
        graph: A normative graph, its projection, and the interiors of the
            source holons paired with it, in one graph.

    Returns:
        One row per ``proj:Requirement`` with a ``proj:shortName``, by short name.
    """
    columns: dict[str, dict[str, set[Any]]] = defaultdict(lambda: defaultdict(set))
    names: dict[str, str | None] = {}
    requirements: dict[str, Labeled] = {}
    for solution in select(graph, "requirements.rq"):
        iri = str(solution["requirement"])
        requirements[iri] = Labeled(iri, str(solution["shortName"]))
        names[iri] = text(solution.get("name"))
    for solution in select(graph, "requirement-verification-methods.rq"):
        columns[str(solution["requirement"])]["methods"].add(str(solution["method"]))
    for solution in select(graph, "requirement-parents.rq"):
        parent = label(graph, solution["parent"])
        columns[str(solution["requirement"])]["parents"].add(parent)
    for solution in select(graph, "derived-requirements.rq"):
        derived = label(graph, solution["derived"])
        columns[str(solution["requirement"])]["derived"].add(derived)
    for solution in select(graph, "requirement-satisfied-by.rq"):
        claim = Claim(label(graph, solution["element"]), text(solution.get("verdict")))
        columns[str(solution["requirement"])]["satisfied_by"].add(claim)
    for solution in select(graph, "requirement-verified-by.rq"):
        case = label(graph, solution["verificationCase"])
        columns[str(solution["requirement"])]["verification_cases"].add(case)
    for solution in select(graph, "requirement-links.rq"):
        link = Link(label(graph, solution["target"]), str(solution["basis"]))
        columns[str(solution["requirement"])][str(solution["column"])].add(link)
    for solution in select(graph, "requirement-dictionary-entries.rq"):
        entry = Entry(
            Labeled(str(solution["entry"]), str(solution["name"])),
            str(solution["kind"]),
            label(graph, solution["element"]),
        )
        columns[str(solution["requirement"])]["dictionary"].add(entry)
    rows = [
        Row(
            requirement,
            names[iri],
            **{
                column: tuple(sorted(columns[iri][column], key=sort_key))
                for column in list(COLUMNS)[1:]
            },
        )
        for iri, requirement in requirements.items()
    ]
    return tuple(sorted(rows, key=lambda row: (row.requirement.label, row.requirement.iri)))


def gaps(graph: Graph) -> tuple[Gap, ...]:
    """Return the gap analysis of the union of a ref's graphs (R8.2).

    Args:
        graph: As for :func:`matrix`.

    Returns:
        Each gap of each kind in ``GAP_KINDS``, by kind and then by label.
    """
    found: list[Gap] = []
    for kind in GAP_KINDS:
        entries = set()
        for solution in select(graph, kind.query):
            subject = solution["requirement" if "requirement" in solution else "component"]
            short_name = solution.get("shortName")
            labeled = (
                label(graph, subject)
                if short_name is None
                else Labeled(str(subject), str(short_name))
            )
            element = solution.get("element")
            entries.add(Gap(kind.name, labeled, None if element is None else label(graph, element)))
        found.extend(sorted(entries, key=sort_key))
    return tuple(found)


def ref_graph(dataset: HolonicDataset, base: str, ref: RecordedRef) -> tuple[Graph, str, list[str]]:
    """Return the graphs a report on ``ref`` reads, in one graph.

    Args:
        dataset: Holons that ``weft.holons.build_holons`` built.
        base: The project's base.
        ref: A ref the model holon records.

    Returns:
        The union of the version holon's interior and projection and of the
        interior of each source holon paired with it by ``mdl:resolvedAgainst``;
        the commit the ref resolved to; and the source holons' labels, sorted.

    Raises:
        ValueError: The dataset holds no model holon for ``base``, or the
            model holon records no version holon for ``ref``.
    """
    model = dataset.get_holon(model_holon(base))
    if model is None:
        raise ValueError(f"the dataset holds no model holon for the base {base}")
    description = Graph()
    for graph_iri in model.interior_graphs:
        description += dataset.backend.get_graph(graph_iri)
    version = URIRef(version_holon(base, ref))
    commit = description.value(version, MODEL.commit)
    holon = dataset.get_holon(str(version))
    if (URIRef(model.iri), MODEL.recordedRef, version) not in description or holon is None:
        raise ValueError(f"the model holon records no version holon for {ref.full_name}")
    graph = Graph()
    for graph_iri in [*holon.interior_graphs, *holon.projection_graphs]:
        graph += dataset.backend.get_graph(graph_iri)
    names = []
    for source in sorted(
        str(node) for node in description.subjects(MODEL.resolvedAgainst, version)
    ):
        info = dataset.get_holon(source)
        if info is None:
            raise ValueError(f"the source holon {source} paired with {ref.full_name} is no holon")
        names.append(info.label or info.iri)
        for graph_iri in info.interior_graphs:
            graph += dataset.backend.get_graph(graph_iri)
    return graph, "" if commit is None else str(commit), sorted(names)


def report(dataset: HolonicDataset, base: str, ref: RecordedRef) -> Report:
    """Return the traceability matrix and the gap analysis of ``ref``.

    The arguments and errors are those of :func:`ref_graph`.
    """
    graph, commit, sources = ref_graph(dataset, base, ref)
    return Report(ref.full_name, commit, tuple(sources), matrix(graph), gaps(graph))


def cells(row: Row) -> dict[str, tuple[str, ...]]:
    """Return each column of ``row`` after the requirement as its rendered values."""
    values: dict[str, tuple[str, ...]] = {"name": () if row.name is None else (row.name,)}
    for column in list(COLUMNS)[1:]:
        values[column] = tuple(cell_value(value) for value in getattr(row, column))
    return values


def gap_key(gap: Gap) -> tuple[str, str, str | None]:
    """Return what identifies a gap across refs: its kind and the IRIs it names."""
    return gap.kind, gap.subject.iri, None if gap.element is None else gap.element.iri


def compare(base: Report, other: Report) -> Comparison:
    """Return what differs between the reports of two refs.

    Rows are matched by the requirement's IRI and gaps by their kind and the
    IRIs they name. A column differs when its rendered values differ.
    """
    before = {row.requirement.iri: row for row in base.rows}
    after = {row.requirement.iri: row for row in other.rows}
    changed = []
    for iri, row in after.items():
        if iri not in before:
            continue
        old, new = cells(before[iri]), cells(row)
        changes = tuple(
            Change(
                column,
                tuple(value for value in new[column] if value not in old[column]),
                tuple(value for value in old[column] if value not in new[column]),
            )
            for column in COLUMNS
            if old[column] != new[column]
        )
        if changes:
            changed.append(ChangedRow(row.requirement, changes))
    base_gaps = {gap_key(gap) for gap in base.gaps}
    other_gaps = {gap_key(gap) for gap in other.gaps}
    return Comparison(
        base,
        other,
        tuple(row for iri, row in after.items() if iri not in before),
        tuple(row for iri, row in before.items() if iri not in after),
        tuple(changed),
        tuple(gap for gap in other.gaps if gap_key(gap) not in base_gaps),
        tuple(gap for gap in base.gaps if gap_key(gap) not in other_gaps),
    )


def markdown_cell(values: Iterable[str]) -> str:
    """Return values as one Markdown table cell, one value per line."""
    joined = "<br>".join(value.replace("|", "\\|") for value in values)
    return joined or "none"


def render_report(report: Report) -> str:
    """Return the traceability matrix and the gap analysis of one ref as Markdown."""
    sources = ", ".join(report.sources) or "none"
    lines = [
        f"# Traceability of {report.ref}",
        "",
        f"Commit `{report.commit}`. Source holons: {sources}.",
        "",
        "## Traceability matrix",
        "",
        "| Requirement | " + " | ".join(COLUMNS.values()) + " |",
        "|---" * (len(COLUMNS) + 1) + "|",
    ]
    for row in report.rows:
        values = cells(row)
        lines.append(
            f"| {markdown_cell([row.requirement.label])} | "
            + " | ".join(markdown_cell(values[column]) for column in COLUMNS)
            + " |"
        )
    lines += ["", "## Gap analysis", "", "| Gap | Count | Entries |", "|---|---|---|"]
    for kind in GAP_KINDS:
        entries = [gap_text(gap) for gap in report.gaps if gap.kind == kind.name]
        lines.append(f"| {kind.title} | {len(entries)} | {markdown_cell(entries)} |")
    lines += ["", NOT_COMPUTED, ""]
    return "\n".join(lines)


def render_comparison(comparison: Comparison) -> str:
    """Return what differs between two refs' reports as Markdown."""
    base, other = comparison.base, comparison.other
    lines = [
        f"# Comparison of {base.ref} with {other.ref}",
        "",
        f"From commit `{base.commit}` to commit `{other.commit}`.",
        "",
        "## Requirements",
        "",
        "| Change | Requirement | Columns |",
        "|---|---|---|",
    ]
    for row in comparison.added:
        lines.append(f"| new | {markdown_cell([row.requirement.label])} | |")
    for row in comparison.removed:
        lines.append(f"| removed | {markdown_cell([row.requirement.label])} | |")
    for changed in comparison.changed:
        described = [
            f"{COLUMNS[change.column]}: "
            + ", ".join(
                [f"+{value}" for value in change.added] + [f"-{value}" for value in change.removed]
            )
            for change in changed.changes
        ]
        requirement = markdown_cell([changed.requirement.label])
        lines.append(f"| changed | {requirement} | {markdown_cell(described)} |")
    titles = {kind.name: kind.title for kind in GAP_KINDS}
    lines += ["", "## Gaps", "", "| Change | Gap | Entry |", "|---|---|---|"]
    for change, found in (("new", comparison.opened), ("closed", comparison.closed)):
        for gap in found:
            lines.append(f"| {change} | {titles[gap.kind]} | {markdown_cell([gap_text(gap)])} |")
    lines.append("")
    return "\n".join(lines)


def as_data(value: Any) -> Any:
    """Return a report, a comparison, or any value they hold as JSON-serializable data.

    A named tuple becomes an object keyed by its field names, and any other
    tuple a list.
    """
    if isinstance(value, tuple) and hasattr(value, "_asdict"):
        return {key: as_data(item) for key, item in value._asdict().items()}
    if isinstance(value, tuple):
        return [as_data(item) for item in value]
    return value
