"""Run an intent on a recorded ref and a focus element (decision 0010, Intents; R7.1).

:func:`run_in_checkout` runs an intent of the project in a git checkout
(R7.12), :func:`run_each_in_checkout` runs one on several focus elements over
one derivation, :func:`run_in_working_tree` runs one on the files git tracks as
the working tree holds them, and :func:`run_intent` runs one the holons already
built offer.

A run fills an ephemeral working holon from the portal templates the model
holon offers for the intent, validates the holon's membrane against a copy of
the intent's shape graph targeted at the focus element, and removes the holon.
It registers no portal and writes to no other holon's graphs.
"""

from __future__ import annotations

import re
import uuid
from collections.abc import Collection, Iterator, Mapping, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import NamedTuple

from holonic import HolonicDataset, MembraneHealth, MembraneResult, SealedPortalError
from rdflib import PROV, Graph, Literal, Namespace, URIRef

from weft import __version__
from weft.configuration import (
    CONFIGURATION_FILE,
    CONTENT_PROJECTION,
    Configuration,
    ModelSettings,
    RecordedRef,
    is_absolute_iri,
)
from weft.holons import (
    AnyVersion,
    add_layer,
    build_holons,
    capability,
    content_graph,
    content_template,
    model_holon,
    projection_uses,
    version_holon,
    version_label,
    working_tree_holon,
)
from weft.holons import agent as agent_iri
from weft.intent import (
    SH,
    IntentDefinition,
    Origin,
    fragment,
    project_intents,
    read_project_intent,
    shipped_definitions,
    shipped_intents,
    unshipped_intents,
)
from weft.refs import head_branch
from weft.settings import Selection, read_project
from weft.sources import read_sources
from weft.standard_library import resolve
from weft.vocabulary import MODEL, TOOLKIT_PROPERTY

CGA = Namespace("urn:holonic:ontology:")

WORKING_HOLON_TYPES = ("cga:EphemeralHolon", "cga:AggregateHolon")
SEVERITIES = ("Violation", "Warning")

AGENT_NAME = "weft"
"""The name of the agent of a run whose caller names none, whose version is the package's."""

QUALIFIED_NAME_SEGMENT = re.compile(r"((?:'(?:[^'\\]|\\.)*'|[^':])+)::")
"""A segment of a qualified name and the ``::`` after it, a quoted segment kept whole."""
NAME_ESCAPES = {
    "b": "\b",
    "t": "\t",
    "n": "\n",
    "f": "\f",
    "r": "\r",
    '"': '"',
    "'": "'",
    "\\": "\\",
}
"""The escape sequences of a quoted name as the pinned toolkit's lexer reads them and its
``escape_name`` writes them, by the character after the backslash."""


class RunError(ValueError):
    """An intent, a ref, or a focus element is not one the project has, or its name fits several."""


class Denial(NamedTuple):
    """The input of a run that a suspended template closed (R7.8)."""

    template: str
    """The IRI of the template ``traverse_template`` refused."""
    source: str
    """The IRI of the holon the template reads, the input it serves."""
    projection: str | None = None
    """The name of the projection the template reads, when it reads one of the version
    holon's that an intent names besides the summary projection."""


class Finding(NamedTuple):
    """One result of the working holon's membrane validation, at Violation or Warning severity."""

    severity: str
    """``"Violation"`` or ``"Warning"``."""
    focus: str
    """The IRI of the result's focus node."""
    path: str | None
    """The path of the property shape that reported it, in SPARQL property-path syntax, or
    ``None`` for a result of a shape outside the intent's shape graph."""
    message: str
    """The result's message."""
    shape: str | None
    """The IRI of the shape that reported it."""


class WorkingTreeState(NamedTuple):
    """The files a run on the working tree read, against the commit ``HEAD`` names."""

    head: str | None
    """The full hash of the commit ``HEAD`` names, or ``None`` when it names none."""
    paired: RecordedRef
    """The recorded ref whose source holons the run read, the one marked current."""
    changed: tuple[str, ...]
    """The paths, from the top level, of the files that differ from that commit's tree: the
    model's sources and policy shapes, ``weft.toml``, the source holons' files, and the files
    of a project intent's definition. A file the tree holds and git no longer tracks is one."""
    untracked: tuple[str, ...]
    """The paths, from the top level, of the files the model's source patterns match that git
    does not track, the ones it ignores and those of a submodule or of another repository
    inside the working tree included. The run did not read them."""
    sources: tuple[str, ...]
    """The names of the ``[source.<name>]`` tables whose files the run read."""
    branch: str | None
    """The full name of the branch ``HEAD`` names, or ``None`` when ``HEAD`` is detached."""
    left_out_sources: tuple[str, ...]
    """The names of the ``[source.<name>]`` tables that name :attr:`branch` and whose files the
    run did not read, because :attr:`branch` is not :attr:`paired`."""

    @property
    def differs_from_head(self) -> bool:
        """Whether a file the run read differs from the tree of the commit ``HEAD`` names,
        which is true when ``HEAD`` names none.
        """
        return self.head is None or bool(self.changed)


class IntentRun(NamedTuple):
    """The result of one run of an intent."""

    intent: str
    """The intent's name."""
    origin: Origin
    """Whether Weft ships the intent or the project defines it."""
    ref: RecordedRef | None
    """The selected ref, or ``None`` for a run on the working tree."""
    commit: str | None
    """The full hash of the commit the ref resolved to, or ``None`` for a run on the
    working tree."""
    focus: str
    """The IRI of the focus element."""
    agent: str
    """The IRI of the agent the run's provenance names."""
    provenance: Graph
    """The PROV-O record of the run's traversals and validation, each traversal with the
    commit the holon it read was derived from or read at, and the state of a project
    intent's definition."""
    report: MembraneResult | None
    """The working holon's membrane validation, or ``None`` for a denied run."""
    findings: list[Finding]
    """The report's results at Violation and Warning severity."""
    content: Graph | None
    """The triples the intent's shape reaches from the focus element in the working holon,
    or ``None`` when the report has a Violation or the run was denied."""
    denial: Denial | None
    """The input a suspended template closed, or ``None``."""
    working_tree: WorkingTreeState | None = None
    """What a run on the working tree read, or ``None`` for a run on a recorded ref."""


def selected_ref(configuration: Configuration, ref: str) -> RecordedRef:
    """Return the ref ``configuration`` records under the name or full name ``ref``.

    Raises:
        RunError: No recorded ref, or more than one, has that name.
    """
    found = [
        recorded for recorded in configuration.refs if ref in (recorded.name, recorded.full_name)
    ]
    if not found:
        names = sorted(recorded.full_name for recorded in configuration.refs)
        raise RunError(f"{ref!r} is not a recorded ref; the recorded refs are {names}")
    if len(found) > 1:
        raise RunError(f"{ref!r} names more than one recorded ref; give its full name")
    return found[0]


def unescaped(segment: str) -> str:
    """Return a qualified name's segment, unquoted and unescaped when written as ``'...'``.

    Raises:
        RunError: A quoted segment holds an escape :data:`NAME_ESCAPES` does not
            define.
    """
    if not (len(segment) > 1 and segment[0] == segment[-1] == "'"):
        return segment

    def character(escape: re.Match[str]) -> str:
        if escape[1] not in NAME_ESCAPES:
            defined = " ".join(f"\\{key}" for key in NAME_ESCAPES)
            raise RunError(
                f"the quoted name {segment} holds the escape {escape[0]}, which the SysML "
                f"toolkit does not accept in a name; the escapes it accepts are {defined}"
            )
        return NAME_ESCAPES[escape[1]]

    return re.sub(r"\\(.)", character, segment[1:-1])


def name_segments(name: str) -> tuple[str, ...]:
    """Return the segments of a qualified name, each as :func:`unescaped` returns it, or
    ``name`` alone when it is not a qualified name.

    Raises:
        RunError: A quoted segment holds an escape :data:`NAME_ESCAPES` does not
            define.
    """
    written = f"{name}::"
    found = QUALIFIED_NAME_SEGMENT.findall(written)
    if "::".join(found) + "::" != written:
        return (name,)
    return tuple(unescaped(segment) for segment in found)


def focus_element(version: AnyVersion, focus: str) -> str:
    """Return the IRI of the element of ``version`` that ``focus`` names.

    ``focus`` is resolved against the version's normative graph as an element's
    declared short name, or as its qualified name, each of whose segments may
    be the declared short name of the element that segment names. A
    ``focus`` that holds ``::`` is only a name. Any other ``focus`` that
    names no element is returned when it is the IRI of a subject of the
    normative graph.

    Raises:
        RunError: ``focus`` holds a quoted segment with an escape
            :data:`NAME_ESCAPES` does not define, names more than one
            element, or names none and is not the IRI of a subject of the
            normative graph.
    """
    given = name_segments(focus)
    graph = version.normative
    subject = version_label(version)
    short_names: dict[str, set[str]] = {}
    for element, short_name in graph.subject_objects(TOOLKIT_PROPERTY.declaredShortName):
        short_names.setdefault(str(element), set()).add(str(short_name))
    qualified = {
        str(element): name_segments(str(name))
        for element, name in graph.subject_objects(TOOLKIT_PROPERTY.qualifiedName)
    }
    by_name: dict[tuple[str, ...], set[str]] = {}
    for named, segments in qualified.items():
        by_name.setdefault(segments, set()).update(short_names.get(named, set()))
    found = sorted(
        element
        for element in short_names.keys() | qualified.keys()
        if (len(given) == 1 and given[0] in short_names.get(element, ()))
        or (
            len(qualified.get(element, ())) == len(given)
            and all(
                segment in {declared} | by_name.get(qualified[element][: index + 1], set())
                for index, (segment, declared) in enumerate(zip(given, qualified[element]))
            )
        )
    )
    if len(found) > 1:
        raise RunError(
            f"{focus!r} names {len(found)} elements of {subject}: {found}; give the element's IRI"
        )
    if found:
        return found[0]
    if "::" not in focus and is_absolute_iri(focus) and (URIRef(focus), None, None) in graph:
        return focus
    raise RunError(
        f"{focus!r} is not the declared short name or qualified name of an element of "
        f"{subject}, nor the IRI of one"
    )


def read_holons(model: Graph, version: URIRef) -> set[URIRef]:
    """Return the version holon and the source holons a run on ``version`` reads.

    The source holons are those the model holon's description pairs with
    ``version`` by ``mdl:resolvedAgainst`` and those it pairs with no ref.
    """
    holons = {version}
    for source in model.subjects(MODEL.adapter, None):
        paired = model.value(source, MODEL.resolvedAgainst)
        if isinstance(source, URIRef) and paired in (None, version):
            holons.add(source)
    return holons


def boundary(definition: IntentDefinition, focus: str) -> Graph:
    """Return a copy of ``definition``'s shape graph whose focus shape targets ``focus``."""
    shapes = Graph()
    for triple in definition.shapes:
        shapes.add(triple)
    shapes.add((definition.focus, SH.targetNode, URIRef(focus)))
    return shapes


def findings(definition: IntentDefinition, report: MembraneResult) -> list[Finding]:
    """Return the Violation and Warning results of ``report``, each with its property's path.

    The findings are sorted by severity, focus, path, message, and shape.
    """
    found = []
    for result in report.shape_violations:
        if result.severity not in SEVERITIES:
            continue
        shape = URIRef(result.shape_iri) if result.shape_iri else None
        path = definition.paths.get(shape) if shape is not None else None
        found.append(
            Finding(
                result.severity,
                result.focus_node or "",
                path.sparql() if path is not None else None,
                result.message,
                result.shape_iri,
            )
        )
    return sorted(found, key=lambda finding: tuple(part or "" for part in finding))


def definition_state(working: str, definition: IntentDefinition) -> Graph:
    """Return what a run's provenance records of the definition of a project's intent.

    The subject of each triple is the run's working holon, whose IRI no other
    run has. The graph is empty for an intent Weft ships.
    """
    run = URIRef(working)
    state = Graph()
    if definition.working_tree is not None:
        head = definition.working_tree.head
        differs = definition.working_tree.differs_from_head
        state.add((run, MODEL.definitionHeadNamesCommit, Literal(head is not None)))
        state.add((run, MODEL.definitionDiffersFromHead, Literal(differs)))
        if head is not None:
            state.add((run, MODEL.definitionHead, Literal(head)))
    return state


def working_tree_state(working: str, state: WorkingTreeState) -> Graph:
    """Return what a run's provenance records of the working tree the run read.

    The subject of each triple is the run's working holon, as in
    :func:`definition_state`.
    """
    run = URIRef(working)
    recorded = Graph()
    if state.head is not None:
        recorded.add((run, MODEL.workingTreeHead, Literal(state.head)))
    recorded.add((run, MODEL.filesDifferFromHead, Literal(state.differs_from_head)))
    return recorded


def provenance(
    dataset: HolonicDataset,
    working: str,
    model: Graph,
    read: set[URIRef],
    definition: IntentDefinition,
    working_tree: WorkingTreeState | None = None,
) -> Graph:
    """Return the working holon's PROV-O record with the commit of each holon in ``read``.

    The record is the working holon's context graph without holonic's
    ``cga:lastProjectionHash``, the ``mdl:refName`` of each holon read, the
    triples :func:`definition_state` returns, and for a run on the working
    tree those :func:`working_tree_state` returns. Each traversal of the run
    states as ``mdl:usedCommit`` the ``mdl:commit`` or the
    ``mdl:sourceCommit`` that the model holon's description records for the
    holon it read. The record states no commit on a holon in ``read``.
    """
    run = URIRef(working)
    record = definition_state(working, definition)
    if working_tree is not None:
        record += working_tree_state(working, working_tree)
    context = f"{working}/context"
    if dataset.backend.graph_exists(context):
        for triple in dataset.backend.get_graph(context):
            if triple[1] != CGA.lastProjectionHash:
                record.add(triple)
    for holon in read:
        for name in model.objects(holon, MODEL.refName):
            record.add((holon, MODEL.refName, name))
        commits = [*model.objects(holon, MODEL.commit), *model.objects(holon, MODEL.sourceCommit)]
        for traversal in set(record.subjects(PROV.used, holon)):
            if (traversal, PROV.generated, run) in record:
                for commit in commits:
                    record.add((traversal, MODEL.usedCommit, commit))
    return record


# Provisional: zwelz3/weft#280 replaces this function by a selection the template states,
# once the pinned holonic reads part of a layer (zwelz3/holonic#168). A template of holonic
# 0.9 reads every projection graph its source holon registers.
@contextmanager
def reading_only(dataset: HolonicDataset, holon: str, graphs: Collection[str]) -> Iterator[None]:
    """Leave only ``graphs`` registered as projections of ``holon`` inside the block.

    The other registrations are removed from the registry of ``dataset``, and
    restored when the block ends or raises. No other thread may read
    ``dataset`` in the meantime.
    """
    found = dataset.get_holon(holon)
    registered = [] if found is None else found.projection_graphs
    hidden = " ".join(
        f"<{holon}> <{CGA.hasProjection}> <{graph}> ."
        for graph in registered
        if graph not in graphs
    )
    if not hidden:
        yield
        return
    registrations = f"{{ GRAPH <{dataset.registry_iri}> {{ {hidden} }} }}"
    dataset.backend.update(f"DELETE DATA {registrations}")
    try:
        yield
    finally:
        dataset.backend.update(f"INSERT DATA {registrations}")


def run_on_version(
    dataset: HolonicDataset,
    configuration: Configuration,
    definition: IntentDefinition,
    version: URIRef,
    label: str,
    focus: str,
    agent_name: str,
    working_tree: WorkingTreeState | None = None,
) -> IntentRun:
    """Run an intent the model holon offers on the version holon ``version``.

    ``label`` names the version in the working holon's label and in errors, and
    ``working_tree`` states what a run on the working tree read.
    The other arguments, the run, and the errors are those of
    :func:`run_intent`, except that the run has no ``ref``, and that its
    ``commit`` is ``None`` when the model holon records none for ``version``.
    """
    base = configuration.project_base()
    model = dataset.backend.get_graph(f"{model_holon(base)}/interior")
    offered = capability(base, definition.name)
    if (URIRef(model_holon(base)), CGA.providesCapability, URIRef(offered)) not in model:
        raise ValueError(f"the model holon does not offer the intent {definition.name!r}")
    read = read_holons(model, version)
    templates = [
        template
        for template in dataset.find_portal_templates(capability=offered)
        if URIRef(template.source_iri) in read
    ]
    templates.sort(key=lambda template: (template.source_iri != str(version), template.iri))
    if not templates or templates[0].source_iri != str(version):
        raise ValueError(f"no template of {definition.name!r} reads {label}")
    reads_content = content_template(templates[0].iri)
    content_graphs = {content_graph(str(version))}
    summary_graphs = projection_uses(str(version)).keys() - content_graphs
    run_agent = agent_iri(base, agent_name)
    working = f"{base}holon/working/{uuid.uuid4().hex}"
    denial, report, content = None, None, None
    traversed: set[URIRef] = set()
    try:
        for holon_type in WORKING_HOLON_TYPES:
            dataset.add_holon(working, f"{definition.name} on {label}", holon_type=holon_type)
        add_layer(dataset, working, "boundary", boundary(definition, focus))
        for template in templates:
            of_content = template.iri == reads_content
            read_graphs = content_graphs if of_content else summary_graphs
            try:
                with reading_only(dataset, str(version), read_graphs):
                    dataset.traverse_template(
                        template.iri, working, validate=False, agent_iri=run_agent
                    )
            except SealedPortalError as refused:
                if not refused.declared_not_traversable:
                    raise
                projection = CONTENT_PROJECTION if of_content else None
                denial = Denial(template.iri, template.source_iri, projection)
                break
            traversed.add(URIRef(template.source_iri))
        if denial is None:
            report = dataset.validate_membrane(working)
            dataset.record_validation(working, report.health, run_agent)
            if report.health != MembraneHealth.COMPROMISED:
                interior = dataset.backend.get_graph(f"{working}/interior")
                content = fragment(interior, definition.paths.values(), URIRef(focus))
        record = provenance(dataset, working, model, traversed, definition, working_tree)
    finally:
        dataset.remove_holon(working)
    commit = model.value(version, MODEL.commit)
    return IntentRun(
        definition.name,
        definition.origin,
        None,
        None if commit is None else str(commit),
        focus,
        run_agent,
        record,
        report,
        [] if report is None else findings(definition, report),
        content,
        denial,
        working_tree,
    )


def run_intent(
    dataset: HolonicDataset,
    configuration: Configuration,
    definition: IntentDefinition,
    ref: str,
    focus: str,
    agent_name: str,
) -> IntentRun:
    """Run an intent the model holon offers on a recorded ref and a focus element.

    The run creates a working holon typed ``cga:EphemeralHolon`` and
    ``cga:AggregateHolon`` under the project's base, registers as its boundary
    a copy of the intent's shape graph whose focus shape targets ``focus``,
    and traverses into it, with the agent ``weft.holons.agent(base,
    agent_name)``, the intent's template that reads the summary projection of
    the ref's version holon, the one that reads its content projection when
    the intent has one, and its templates whose source is a source holon paired
    with the ref or with no ref. It then validates the working holon's membrane and
    removes the holon. A template ``traverse_template`` refuses because it
    has ``cga:isTraversable false`` ends the run with a denial, and no other
    template is traversed. The working holon is removed whether the run
    completes or raises.

    Args:
        dataset: The dataset ``weft.holons.build_holons`` built for the project.
        configuration: The project's configuration, read from the working tree.
        definition: The intent's definition.
        ref: The selected recorded ref, by its name or its full name.
        focus: The IRI of the focus element.
        agent_name: The name of the agent that runs the intent.

    Returns:
        The run, whose content is ``None`` when the run is denied or its
        report has a Violation.

    Raises:
        RunError: ``ref`` names no recorded ref or several.
        ValueError: The model holon does not offer the intent, or it offers no
            template of the intent for the ref.
        holonic.SealedPortalError: A template is sealed by its type rather
            than suspended with ``cga:isTraversable false``.
    """
    selected = selected_ref(configuration, ref)
    version = URIRef(version_holon(configuration.project_base(), selected))
    ran = run_on_version(
        dataset, configuration, definition, version, selected.full_name, focus, agent_name
    )
    return ran._replace(ref=selected)


class Offered(NamedTuple):
    """An intent a checkout's configuration offers, with what a run of it reads first."""

    file: Path
    """The working tree's ``weft.toml``, as an absolute path."""
    configuration: Configuration
    """The working tree's configuration."""
    model: ModelSettings
    """The model settings of the working tree's configuration and the selection."""
    definition: IntentDefinition
    """The intent's definition."""
    definitions: Mapping[str, IntentDefinition]
    """The definitions of the intents Weft ships and of the intent."""
    left_out: Collection[str]
    """The names of the configured intents whose definitions are not read."""
    foci: list[str]
    """The focus elements given."""


def offered_intent(
    root: Path,
    intent: str,
    foci: Sequence[str | None],
    configuration: Path | None,
    selection: Selection,
) -> Offered:
    """Read the configuration and the definition of ``intent``, as :func:`run_in_checkout`
    states, without reading the model.

    Raises:
        RunError: The configuration does not offer ``intent``, or ``foci``
            holds ``None``.
        Exception: Every other error is raised as :func:`run_in_checkout` states.
    """
    file = (root / CONFIGURATION_FILE if configuration is None else configuration).absolute()
    settled, model = read_project(file, selection)
    core = intent in shipped_intents() and settled.intents_directory is not None
    own = unshipped_intents(settled) if core else project_intents(root, settled, str(file))
    offered = sorted(configured.name for configured in settled.intents)
    if intent not in offered:
        raise RunError(f"the model offers no intent {intent!r}; it offers {offered}")
    definitions = shipped_definitions()
    if intent in own:
        definitions[intent] = read_project_intent(root, settled, intent, str(file))
    definition = definitions[intent]
    named = [focus for focus in foci if focus is not None]
    if len(named) < len(foci):
        raise RunError(
            f"the intent {intent!r} targets its focus shape {definition.focus} at a focus "
            "element, and no focus was given; give focus, the element's declared short name, "
            "qualified name, or IRI"
        )
    left_out = [name for name in own if name != intent]
    return Offered(file, settled, model, definition, definitions, left_out, named)


def run_each_in_checkout(
    root: Path,
    intent: str,
    ref: str,
    foci: Sequence[str | None],
    *,
    configuration: Path | None = None,
    selection: Selection = Selection(),
    library: Path | None = None,
    agent: str | None = None,
) -> list[IntentRun | RunError]:
    """Run an intent on a recorded ref and each focus element of ``foci``, over one derivation.

    Each run is the one :func:`run_in_checkout` makes for its focus. The
    refs are derived, the source holons read, and the holons built once for
    all of them. A focus that :func:`focus_element` refuses stops no other
    run.

    Args:
        root: As :func:`run_in_checkout` takes it.
        intent: As :func:`run_in_checkout` takes it.
        ref: As :func:`run_in_checkout` takes it.
        foci: The focus elements, each as :func:`run_in_checkout` takes one.
        configuration: As :func:`run_in_checkout` takes it.
        selection: As :func:`run_in_checkout` takes it.
        library: As :func:`run_in_checkout` takes it.
        agent: As :func:`run_in_checkout` takes it.

    Returns:
        One entry per entry of ``foci``, in the order of ``foci``: the run, or
        the :class:`RunError` that :func:`run_in_checkout` raises when
        :func:`focus_element` refuses the focus.

    Raises:
        TypeError: ``foci`` is a string.
        RunError: The configuration does not offer ``intent``, ``foci`` holds
            ``None``, or ``ref`` is refused as :func:`selected_ref` states.
        Exception: Every other error is raised as :func:`run_in_checkout`
            states, and no run is returned.
    """
    from weft.versions import derive_refs

    if isinstance(foci, str):
        raise TypeError(f"foci is the string {foci!r}; give a sequence of focus elements")
    offered = offered_intent(root, intent, foci, configuration, selection)
    settled = offered.configuration
    selected = selected_ref(settled, ref)
    # ``weft intent run`` and ``weft mcp`` have checked the directory they name, with the
    # depth limit or with the option that lifts it, so this check does not apply the limit.
    holding = resolve(library, deep=library is not None)
    versions = derive_refs(root, settled, offered.file, selection, holding)
    (version,) = [derived for derived in versions if derived.ref == selected]
    elements: list[str | RunError] = []
    for focus in offered.foci:
        try:
            elements.append(focus_element(version, focus))
        except RunError as refused:
            # The traceback holds this frame, and with it every derived graph, for as
            # long as the caller keeps the entry.
            elements.append(refused.with_traceback(None))
    refusals: list[IntentRun | RunError] = [
        element for element in elements if isinstance(element, RunError)
    ]
    if len(refusals) == len(elements):
        return refusals
    dataset = build_holons(
        settled,
        versions,
        read_sources(root, settled, versions),
        definitions=offered.definitions,
        left_out=offered.left_out,
    )
    agent_name = f"{AGENT_NAME}/{__version__}" if agent is None else agent
    return [
        element
        if isinstance(element, RunError)
        else run_intent(
            dataset, settled, offered.definition, selected.full_name, element, agent_name
        )
        for element in elements
    ]


def run_in_checkout(
    root: Path,
    intent: str,
    ref: str,
    focus: str | None,
    *,
    configuration: Path | None = None,
    selection: Selection = Selection(),
    library: Path | None = None,
    agent: str | None = None,
) -> IntentRun:
    """Run an intent a project offers on a recorded ref and a focus element of its checkout.

    Every recorded ref is derived from its commit, and every source holon
    the configurations name is read. The definition of an intent the project
    defines is read from the working tree, and no other project intent's is.
    A run of an intent Weft ships reads no project intent and, when the
    ``intents`` key is set, neither checks its value nor refuses a table that
    names another intent.
    ``weft intent run`` and the MCP service's ``run_intent`` make this call.

    Args:
        root: The project's root directory, in a git working tree.
        intent: The name of the intent.
        ref: The recorded ref, by its name or its full name.
        focus: The focus element, as :func:`focus_element` reads it in the
            selected ref; ``None`` is refused.
        configuration: The project's ``weft.toml``, by default the one in ``root``.
        selection: The model settings that override the configuration's
            ``[model]`` table.
        library: The standard library directory. A directory given is
            searched for the library's files at every depth. Without one, the
            directory is the one ``weft.standard_library.resolve`` finds,
            with the limit of its search.
        agent: The name of the agent that runs the intent, by default
            ``weft/{package version}``.

    Returns:
        The run, whose ``origin`` states whether Weft ships the intent or the
        project defines it.

    Raises:
        RunError: The configuration does not offer ``intent``, ``focus`` is
            ``None`` or is refused as :func:`focus_element` states, or ``ref``
            is refused as :func:`selected_ref` states.
        weft.intent.IntentError: ``intent`` is the project's and is refused as
            ``weft.intent.read_project_intent`` states.
        weft.standard_library.LibraryError: No standard library directory is
            found, or the directory does not hold the library.
        weft.refs.RefError: A ref, a configuration, a source, or a source
            holon's file cannot be read.
        weft.configuration.ConfigurationError: A configuration is invalid, a
            base the derivation needs is not set, or the intents are refused
            as ``weft.intent.project_intents`` states, which a run of an
            intent Weft ships checks only without the ``intents`` key.
        weft.toolkit.ToolkitError: The toolkit cannot export the sources.
        weft.normative.DerivationError: The derivation fails.
        weft.adapters.AdapterError: A source holon's file does not hold what
            its adapter reads.
        holonic.SealedPortalError: As :func:`run_intent` states.
        OSError: The configuration or a definition cannot be read.
    """
    (ran,) = run_each_in_checkout(
        root,
        intent,
        ref,
        [focus],
        configuration=configuration,
        selection=selection,
        library=library,
        agent=agent,
    )
    if isinstance(ran, RunError):
        raise ran
    return ran


def left_out_sources(
    configuration: Configuration, branch: str | None, paired: RecordedRef
) -> tuple[str, ...]:
    """Return the names of the sources that name ``branch``, when it is not ``paired``."""
    named = {source.name: configuration.recorded_ref(source) for source in configuration.sources}
    return tuple(
        sorted(
            name
            for name, ref in named.items()
            if ref is not None and ref != paired and ref.full_name == branch
        )
    )


def run_in_working_tree(
    root: Path,
    intent: str,
    focus: str | None,
    *,
    configuration: Path | None = None,
    selection: Selection = Selection(),
    library: Path | None = None,
    agent: str | None = None,
) -> IntentRun:
    """Run an intent a project offers on the working tree and a focus element of it.

    The model's sources, the policy shapes, and ``weft.toml`` are the files
    git tracks, with the contents the working tree holds, as ``weft
    validate`` reads them. No recorded ref is resolved or derived. The source
    holons are those paired with the recorded ref marked current and those
    paired with no ref. The file of a source whose table names no commit is
    read from the working tree, and its keys resolve against the working
    tree's model. ``weft intent run --working-tree`` makes this call, and the
    MCP service does not.

    Args:
        root: As :func:`run_in_checkout` takes it.
        intent: As :func:`run_in_checkout` takes it.
        focus: The focus element, as :func:`focus_element` reads it in the
            working tree's model; ``None`` is refused.
        configuration: As :func:`run_in_checkout` takes it.
        selection: As :func:`run_in_checkout` takes it.
        library: As :func:`run_in_checkout` takes it.
        agent: As :func:`run_in_checkout` takes it.

    Returns:
        The run, whose ``ref`` and ``commit`` are ``None`` and whose
        ``working_tree`` states what it read.

    Raises:
        weft.refs.RefError: git does not track ``weft.toml`` or the file of a
            source holon, or a file cannot be read.
        Exception: Every other error is raised as :func:`run_in_checkout`
            states, except those of a recorded ref. An error that the model, the
            focus, or a source holon raises has a note for each file the source
            patterns match that git does not track.
    """
    from weft.versions import (
        configuration_path,
        derive_working_tree_version,
        untracked_sources,
    )

    file = (root / CONFIGURATION_FILE if configuration is None else configuration).absolute()
    configured_at = configuration_path(root, file)
    offered = offered_intent(root, intent, [focus], file, selection)
    settled, definition = offered.configuration, offered.definition
    holding = resolve(library, deep=library is not None)
    untracked = untracked_sources(root, offered.model.sources, every=True)
    try:
        version = derive_working_tree_version(root, settled, file, offered.model, holding)
        element = focus_element(version, offered.foci[0])
        sources = read_sources(root, settled, [version])
    except Exception as error:
        for path in untracked:
            error.add_note(f"{path} is not tracked by git and was not read")
        raise
    dataset = build_holons(
        settled, [version], sources, definitions=offered.definitions, left_out=offered.left_out
    )
    changed = {*version.changed}
    changed.update(source.configured.path for source in sources if source.differs_from_head)
    if version.working_tree.differs_from_head:
        changed.add(configured_at)
    if definition.working_tree is not None:
        changed.update(definition.working_tree.changed)
    branch = head_branch(root)
    state = WorkingTreeState(
        version.working_tree.head,
        version.paired,
        tuple(sorted(changed)),
        tuple(untracked),
        tuple(sorted(source.configured.name for source in sources)),
        branch,
        left_out_sources(settled, branch, version.paired),
    )
    return run_on_version(
        dataset,
        settled,
        definition,
        URIRef(working_tree_holon(settled.project_base())),
        version_label(version),
        element,
        f"{AGENT_NAME}/{__version__}" if agent is None else agent,
        state,
    )
