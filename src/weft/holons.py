"""Organize a project's derived graphs and its sources as holons (decisions 0003 and 0010).

Each recorded ref is a version holon, each source graph the caller names is a
source holon, and one model holon describes the project and reaches every
version and source holon through an icon portal. ``docs/graph-contract.md``
(Holons) states the IRIs this module mints and the triples it writes.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import NamedTuple

from holonic import HolonicDataset
from rdflib import RDF, RDFS, Graph, Literal, Namespace, URIRef

from weft import profile
from weft.adapters import SourceGraph
from weft.configuration import Configuration, RecordedRef
from weft.normative import escape_name
from weft.projection import Projection
from weft.vocabulary import MODEL

CGA = Namespace("urn:holonic:ontology:")

ICON_PORTAL = "cga:IconPortal"
SEALED_PORTAL = "cga:SealedPortal"
"""The exact type Weft seals a portal with, never a subclass of it (decision 0010)."""

DATA_HOLON = "cga:DataHolon"
MODEL_HOLON_TYPES = ("cga:IndexHolon", "cga:PersistentHolon")
SOURCE = "source"


class Version(NamedTuple):
    """One recorded ref, derived from the commit it resolved to."""

    ref: RecordedRef
    """The ref as the configuration records it."""
    commit: str
    """The full hash of the commit the ref resolved to."""
    normative: Graph
    """The normative graph."""
    projection: Projection
    """The projection of the normative graph."""


class Source(NamedTuple):
    """The graph of one source holon and the recorded ref its keys were resolved against."""

    graph: Graph | SourceGraph
    """The source holon's interior, such as an adapter's graph."""
    resolved_against: RecordedRef | None = None
    """The recorded ref whose normative graph the adapter resolved the source's keys
    against, or ``None`` for a source that resolves no key against a normative graph."""


class Intent(NamedTuple):
    """An intent the model offers, as the model holon's description states it."""

    name: str
    """The intent's name, from which its capability's IRI is minted."""
    shapes: str
    """The IRI of the intent's shape graph."""
    sources: tuple[str, ...]
    """The names of the source holons the intent reads."""


def project_node(base: str) -> str:
    """Return the IRI of the project with base ``base``."""
    return f"{base}project"


def model_holon(base: str) -> str:
    """Return the IRI of the model holon of the project with base ``base``."""
    return f"{base}holon/model"


def policy_boundary(base: str) -> str:
    """Return the IRI of the boundary graph every version holon of the project registers."""
    return f"{base}holon/boundary/policy"


def holon(base: str, kind: str, name: str) -> str:
    """Return the IRI of a version holon (``kind`` ``branch`` or ``tag``) or a source holon."""
    return f"{base}holon/{kind}/{escape_name(name)}"


def version_holon(base: str, ref: RecordedRef) -> str:
    """Return the IRI of the version holon of ``ref``."""
    return holon(base, ref.kind, ref.name)


def source_holon(base: str, name: str) -> str:
    """Return the IRI of the source holon named ``name``."""
    return holon(base, SOURCE, name)


def model_portal(base: str, kind: str, name: str) -> str:
    """Return the IRI of the model holon's portal to the holon ``holon(base, kind, name)``."""
    return f"{model_holon(base)}/portal/{kind}/{escape_name(name)}"


def capability(base: str, name: str) -> str:
    """Return the IRI of the capability of the intent named ``name``."""
    return f"{model_holon(base)}/capability/{escape_name(name)}"


def not_traversable(subject: str) -> str:
    """Return the Turtle triple giving ``subject`` the ``cga:isTraversable`` value boolean false."""
    return f"<{subject}> cga:isTraversable {Literal(False).n3()} ."


def register_layer(dataset: HolonicDataset, holon: str, layer: str, graph_iri: str) -> str:
    """Register the stored graph ``graph_iri`` as the layer ``layer`` of ``holon``.

    ``layer`` is ``interior``, ``boundary``, ``projection``, or ``context``.
    The graph's contents are kept.

    Returns:
        The graph's IRI.
    """
    register = {
        "interior": dataset.add_interior,
        "boundary": dataset.add_boundary,
        "projection": dataset.add_projection,
        "context": dataset.add_context,
    }[layer]
    return register(holon, "", graph_iri=graph_iri)


def own_boundary(dataset: HolonicDataset, holon: str) -> str:
    """Register the graph ``{holon}/boundary`` as a boundary of ``holon``, keeping its contents.

    Returns:
        The graph's IRI.
    """
    return register_layer(dataset, holon, "boundary", f"{holon}/boundary")


def add_portal(
    dataset: HolonicDataset,
    portal: str,
    source: str,
    target: str,
    label: str,
    *,
    sealed: bool = False,
    traversable: bool = True,
) -> str:
    """Declare a portal from ``source`` to ``target`` in the boundary graph ``{source}/boundary``.

    The graph is registered as a boundary of ``source``. The portal is a
    ``cga:IconPortal``, or of the exact type ``cga:SealedPortal`` when
    ``sealed``. With ``traversable`` false it carries ``cga:isTraversable
    false`` as an ``xsd:boolean``.

    Returns:
        The portal's IRI.
    """
    return dataset.add_portal(
        portal,
        source,
        target,
        portal_type=SEALED_PORTAL if sealed else ICON_PORTAL,
        extra_ttl=None if traversable else not_traversable(portal),
        label=label,
        graph_iri=own_boundary(dataset, source),
    )


def add_template(
    dataset: HolonicDataset,
    template: str,
    offering: str,
    source: str,
    query: str,
    served: str,
    label: str,
    *,
    traversable: bool = True,
) -> str:
    """Declare a portal template that the holon ``offering`` offers, in ``{offering}/boundary``.

    The graph is registered as a boundary of ``offering``. The template is
    typed ``cga:PortalTemplate`` only and serves the capability ``served``.
    With ``traversable`` false it is suspended: it carries
    ``cga:isTraversable false`` as an ``xsd:boolean`` and keeps
    serving the capability.

    Returns:
        The template's IRI.
    """
    return dataset.add_portal_template(
        template,
        offering,
        source,
        query,
        capabilities=[served],
        extra_ttl=None if traversable else not_traversable(template),
        label=label,
        graph_iri=own_boundary(dataset, offering),
    )


def add_layer(dataset: HolonicDataset, holon: str, layer: str, graph: Graph) -> str:
    """Store ``graph`` as the graph ``{holon}/{layer}`` and register it as that layer of ``holon``.

    ``layer`` is as for :func:`register_layer`.

    Returns:
        The graph's IRI.
    """
    graph_iri = f"{holon}/{layer}"
    dataset.backend.put_graph(graph_iri, graph)
    return register_layer(dataset, holon, layer, graph_iri)


def checked_inputs(
    configuration: Configuration,
    versions: Sequence[Version],
    sources: Mapping[str, Source],
    intents: Sequence[Intent],
) -> None:
    """Refuse versions, sources, and intents that do not describe one model.

    Raises:
        ValueError: The versions are not one per recorded ref; a source was
            resolved against a ref the configuration does not record; or an
            intent's name repeats or it names a source holon not in ``sources``.
    """
    recorded = sorted((ref.kind, ref.name) for ref in configuration.refs)
    given = sorted((version.ref.kind, version.ref.name) for version in versions)
    if recorded != given:
        raise ValueError(f"the versions {given} are not one per recorded ref {recorded}")
    for name, source in sorted(sources.items()):
        ref = source.resolved_against
        if ref is not None and (ref.kind, ref.name) not in recorded:
            raise ValueError(
                f"source {name!r} was resolved against {ref.full_name}, which is not recorded"
            )
    names = [intent.name for intent in intents]
    repeated = sorted({name for name in names if names.count(name) > 1})
    if repeated:
        raise ValueError(f"intents {repeated} are given more than once")
    for intent in intents:
        missing = sorted(set(intent.sources) - set(sources))
        if missing:
            raise ValueError(f"intent {intent.name!r} reads source holons {missing} not given")


def build_holons(
    configuration: Configuration,
    versions: Sequence[Version],
    sources: Mapping[str, Source],
    intents: Sequence[Intent] = (),
    policy: Graph | None = None,
) -> HolonicDataset:
    """Build the version holons, the source holons, and the model holon of one project.

    Args:
        configuration: The project's configuration, which names the
            project's base and repository and records the refs.
        versions: One derived version per recorded ref, such as
            ``weft.versions.derive_versions`` returns.
        sources: Each source holon by its name, with the ref its graph was
            resolved against.
        intents: The intents the model offers.
        policy: The policy shapes of the boundary graph every version holon
            registers; the profile's shapes (``weft.profile.shapes()``) by
            default.

    Returns:
        A new dataset on holonic's in-memory backend holding the holons.

    Raises:
        weft.configuration.ConfigurationError: The project's base or
            repository is not configured, or no ref is recorded.
        ValueError: The inputs do not describe one model, as
            :func:`checked_inputs` states.
    """
    base = configuration.project_base()
    repository = configuration.repository_iri()
    current = configuration.current_ref()
    checked_inputs(configuration, versions, sources, intents)
    policy = profile.shapes() if policy is None else policy
    dataset = HolonicDataset()
    model = model_holon(base)
    description = Graph()
    description.add((URIRef(model), MODEL.project, URIRef(project_node(base))))
    description.add((URIRef(model), MODEL.repository, URIRef(repository)))
    description.add((URIRef(model), MODEL.currentRef, URIRef(version_holon(base, current))))
    with dataset.batch():
        for holon_type in MODEL_HOLON_TYPES:
            dataset.add_holon(model, f"Model of {base}", holon_type=holon_type)
        dataset.backend.put_graph(policy_boundary(base), policy)
        for version in versions:
            iri = version_holon(base, version.ref)
            dataset.add_holon(iri, version.ref.full_name, member_of=model, holon_type=DATA_HOLON)
            add_layer(dataset, iri, "interior", version.normative)
            add_layer(dataset, iri, "projection", version.projection.graph)
            register_layer(dataset, iri, "boundary", policy_boundary(base))
            context = Graph()
            for graph in (context, description):
                graph.add((URIRef(iri), MODEL.refName, Literal(version.ref.full_name)))
                graph.add((URIRef(iri), MODEL.commit, Literal(version.commit)))
            add_layer(dataset, iri, "context", context)
            description.add((URIRef(model), MODEL.recordedRef, URIRef(iri)))
            portal = model_portal(base, version.ref.kind, version.ref.name)
            add_portal(dataset, portal, model, iri, version.ref.full_name)
        for name, source in sorted(sources.items()):
            iri = source_holon(base, name)
            dataset.add_holon(iri, name, holon_type=DATA_HOLON)
            graph = source.graph.graph if isinstance(source.graph, SourceGraph) else source.graph
            add_layer(dataset, iri, "interior", graph)
            add_portal(dataset, model_portal(base, SOURCE, name), model, iri, name)
            if source.resolved_against is not None:
                resolved = URIRef(version_holon(base, source.resolved_against))
                description.add((URIRef(iri), MODEL.resolvedAgainst, resolved))
        for intent in intents:
            offered = URIRef(capability(base, intent.name))
            description.add((URIRef(model), CGA.providesCapability, offered))
            description.add((offered, RDF.type, CGA.Capability))
            description.add((offered, RDFS.label, Literal(intent.name)))
            description.add((offered, CGA.producesOutput, URIRef(intent.shapes)))
            for name in intent.sources:
                description.add((offered, CGA.requiresInput, URIRef(source_holon(base, name))))
        add_layer(dataset, model, "interior", description)
    return dataset
