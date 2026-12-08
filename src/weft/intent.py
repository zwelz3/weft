"""The intents Weft ships: a shape graph and one CONSTRUCT query per input (decision 0010).

Each intent is a directory of ``src/weft/intents/`` holding ``intent.toml`` and
``shape.ttl``. ``intent.toml`` names the intent's label, the node shape of
``shape.ttl`` that a run targets at its focus element, the query that reads
the selected ref's version holon, and the query that reads a source holon of
each adapter the intent reads::

    label = "Verification task for a requirement"
    focus = "RequirementShape"
    version = "requirement.rq"

    [sources]
    dictionary = "dictionary.rq"

A query is named by its file in ``src/weft/intents/queries/``, which every
intent reads its queries from. The shape graph's IRI is ``{INTENT}{name}``
and its shapes are minted under ``{INTENT}{name}#``. Each property shape of the
focus shape states a path from the focus element: an IRI, an ``sh:inversePath``
of one, or a list of those. No shape of the graph has a target and none states
an ``sh:sparql`` constraint, so a run validates only what the focus shape's
property shapes require of the focus element.
"""

from __future__ import annotations

import tomllib
from collections.abc import Mapping
from pathlib import Path
from typing import NamedTuple

from rdflib import OWL, RDF, RDFS, BNode, Graph, Namespace, URIRef
from rdflib.collection import Collection
from rdflib.plugins.sparql import prepareQuery
from rdflib.term import Node

from weft.configuration import ADAPTERS
from weft.vocabulary import INTENT

SH = Namespace("http://www.w3.org/ns/shacl#")

INTENTS = Path(__file__).with_name("intents")
"""The directory of the intents Weft ships, one subdirectory per intent."""

QUERIES = INTENTS / "queries"
"""The directory of the intents' CONSTRUCT queries."""

DEFINITION_FILE = "intent.toml"
SHAPES_FILE = "shape.ttl"
DEFINITION_KEYS = frozenset({"label", "focus", "version", "sources"})
TARGETS = (SH.targetNode, SH.targetClass, SH.targetSubjectsOf, SH.targetObjectsOf, SH.target)
SHAPE_PARAMETERS = (
    *TARGETS,
    SH.property,
    SH.node,
    SH.path,
    SH["class"],
    SH.datatype,
    SH.nodeKind,
    SH.minCount,
    SH.maxCount,
    SH.minExclusive,
    SH.minInclusive,
    SH.maxExclusive,
    SH.maxInclusive,
    SH.minLength,
    SH.maxLength,
    SH.pattern,
    SH.languageIn,
    SH.uniqueLang,
    SH.equals,
    SH.disjoint,
    SH.lessThan,
    SH.lessThanOrEquals,
    SH["not"],
    SH["and"],
    SH["or"],
    SH.xone,
    SH.qualifiedValueShape,
    SH.closed,
    SH.hasValue,
    SH["in"],
    SH.sparql,
)
"""The predicates whose subject SHACL reads as a shape."""
SHAPE_VALUES = (SH.property, SH.node, SH["not"], SH.qualifiedValueShape)
SHAPE_LISTS = (SH["and"], SH["or"], SH.xone)


class IntentError(ValueError):
    """An intent's definition is malformed."""


class Step(NamedTuple):
    """One step of a property shape's path: a property, read forward or inverse."""

    predicate: URIRef
    """The property."""
    inverse: bool
    """Whether the step is ``sh:inversePath`` of :attr:`predicate`."""

    def sparql(self) -> str:
        """Return the step in SPARQL property-path syntax, ``<p>`` or ``^<p>``."""
        return f"{'^' if self.inverse else ''}{self.predicate.n3()}"


class PropertyPath(NamedTuple):
    """The path of a property shape, a sequence of one or more steps."""

    steps: tuple[Step, ...]
    """The steps, in order from the focus node."""

    def sparql(self) -> str:
        """Return the path in SPARQL property-path syntax, such as ``^<p>/<q>``."""
        return "/".join(step.sparql() for step in self.steps)


def shape_graph(name: str) -> str:
    """Return the IRI of the shape graph of the intent ``name`` Weft ships."""
    return f"{INTENT}{name}"


class IntentDefinition(NamedTuple):
    """An intent Weft ships."""

    name: str
    """The intent's name, its directory's name."""
    label: str
    """The intent's label."""
    shapes: Graph
    """The intent's shape graph."""
    focus: URIRef
    """The node shape a run targets at its focus element."""
    version_query: str
    """The CONSTRUCT query that reads the selected ref's version holon."""
    source_queries: Mapping[str, str]
    """The CONSTRUCT query that reads a source holon, by the adapter that wrote it."""
    query_files: Mapping[str, str]
    """The file in :data:`QUERIES` of each query, by input: ``version`` or an adapter."""

    @property
    def iri(self) -> str:
        """Return the IRI of the intent's shape graph."""
        return shape_graph(self.name)


def shipped_intents() -> list[str]:
    """Return the names of the intents Weft ships, in name order."""
    return sorted(path.parent.name for path in INTENTS.glob(f"*/{DEFINITION_FILE}"))


def path_step(shapes: Graph, node: Node | None) -> Step | None:
    """Return the step ``node`` states, or ``None`` for a node that states no step."""
    if isinstance(node, URIRef):
        return Step(node, False)
    inverse = shapes.value(node, SH.inversePath) if node is not None else None
    if isinstance(inverse, URIRef) and len(set(shapes.predicate_objects(node))) == 1:
        return Step(inverse, True)
    return None


def property_path(shapes: Graph, shape: Node) -> PropertyPath:
    """Return the path of the property shape ``shape``.

    Raises:
        IntentError: The shape has no path, or a path that is not an IRI, an
            ``sh:inversePath`` of an IRI, or a list of those.
    """
    path = shapes.value(shape, SH.path)
    step = path_step(shapes, path)
    if step is not None:
        return PropertyPath((step,))
    members = list(Collection(shapes, path)) if isinstance(path, BNode) else []
    steps = [path_step(shapes, member) for member in members]
    if steps and all(step is not None for step in steps):
        return PropertyPath(tuple(step for step in steps if step is not None))
    raise IntentError(
        f"property shape {shape} has a path that is not an IRI, an inverse of one, or a list "
        "of those"
    )


def property_shapes(shapes: Graph, focus: URIRef) -> list[tuple[Node, PropertyPath]]:
    """Return each property shape of the node shape ``focus`` with its path, in IRI order.

    Raises:
        IntentError: A property shape has a path :func:`property_path` refuses,
            or names a node shape with ``sh:node``.
    """
    found = []
    for member in sorted(shapes.objects(focus, SH.property), key=str):
        if (member, SH.node, None) in shapes:
            raise IntentError(
                f"property shape {member} names a node shape; an intent states each property "
                "as a path from the focus"
            )
        found.append((member, property_path(shapes, member)))
    return found


def fragment(data: Graph, shapes: Graph, focus_shape: URIRef, node: Node) -> Graph:
    """Return the triples of ``data`` the paths of ``focus_shape``'s property shapes traverse.

    Each path is followed from ``node`` step by step, and each triple a step
    matches from a node the previous step reached is in the fragment.
    """
    found = Graph()
    for _, path in property_shapes(shapes, focus_shape):
        reached = {node}
        for step in path.steps:
            following = set()
            for current in reached:
                if step.inverse:
                    for value in data.subjects(step.predicate, current):
                        found.add((value, step.predicate, current))
                        following.add(value)
                else:
                    for value in data.objects(current, step.predicate):
                        found.add((current, step.predicate, value))
                        following.add(value)
            reached = following
    return found


def read_query(file: object, setting: str, directory: Path) -> tuple[str, str]:
    """Return the name and text of the CONSTRUCT query in the file :data:`QUERIES` holds.

    Raises:
        IntentError: ``file`` is not the name of a file in :data:`QUERIES`,
            or the file holds no CONSTRUCT query.
    """
    if not isinstance(file, str) or "/" in file or not (QUERIES / file).is_file():
        raise IntentError(f"{directory}: {setting} names no file of {QUERIES}: {file!r}")
    text = (QUERIES / file).read_text(encoding="utf-8")
    if prepareQuery(text).algebra.name != "ConstructQuery":
        raise IntentError(f"{directory}: {setting} names {file}, which is not a CONSTRUCT query")
    return file, text


def subclasses(graph: Graph, *classes: URIRef) -> set[Node]:
    """Return ``classes`` and every class ``graph`` states a subclass of one, transitively."""
    return {
        found
        for kind in classes
        for found in graph.transitive_subjects(RDFS.subClassOf, kind)
        if found is not None
    }


def shapes_of(graph: Graph) -> set[Node]:
    """Return every node of ``graph`` that SHACL reads as a shape.

    A shape is a SHACL instance of ``sh:NodeShape`` or ``sh:PropertyShape``,
    a subject of a predicate in :data:`SHAPE_PARAMETERS`, a value of a
    predicate in :data:`SHAPE_VALUES`, or a member of a list a predicate in
    :data:`SHAPE_LISTS` names.
    """
    found: set[Node] = set()
    for kind in subclasses(graph, SH.NodeShape, SH.PropertyShape):
        found.update(graph.subjects(RDF.type, kind))
    for predicate in SHAPE_PARAMETERS:
        found.update(graph.subjects(predicate, None))
    for predicate in SHAPE_VALUES:
        found.update(graph.objects(None, predicate))
    for predicate in SHAPE_LISTS:
        for members in graph.objects(None, predicate):
            found.update(Collection(graph, members))
    return found


def targeted_shapes(graph: Graph) -> set[Node]:
    """Return the shapes of ``graph`` that have a target.

    A shape has a target when it is the subject of a predicate in
    :data:`TARGETS`, or when its type makes it a SHACL class: ``rdfs:Class``,
    ``owl:Class``, or a class ``graph`` states a subclass of either.
    """
    classes = subclasses(graph, RDFS.Class, OWL.Class)
    return {
        shape
        for shape in shapes_of(graph)
        if any((shape, target, None) in graph for target in TARGETS)
        or any((shape, RDF.type, kind) in graph for kind in classes)
    }


def read_intent(name: str, directory: Path | None = None) -> IntentDefinition:
    """Read the intent ``name`` from its directory, by default the one Weft ships.

    Raises:
        IntentError: The directory holds no definition, or the definition
            holds a key other than ``label``, ``focus``, ``version``, and
            ``sources``, names a query :func:`read_query` refuses or an adapter
            that is not one of ``weft.configuration.ADAPTERS``, names a
            focus that is not a node shape of the shape graph whose property
            shapes :func:`property_shapes` accepts, or the shape graph states
            an ``sh:sparql`` constraint or holds a shape
            :func:`targeted_shapes` returns.
        OSError: A file cannot be read.
    """
    directory = INTENTS / name if directory is None else directory
    definition_path = directory / DEFINITION_FILE
    if not definition_path.is_file():
        raise IntentError(f"{directory}: no {DEFINITION_FILE}; Weft ships no intent {name!r}")
    try:
        definition = tomllib.loads(definition_path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as error:
        raise IntentError(f"{definition_path}: {error}") from error
    unknown = sorted(set(definition) - DEFINITION_KEYS)
    if unknown:
        raise IntentError(f"{definition_path}: unknown keys {unknown}")
    label = definition.get("label")
    if not isinstance(label, str) or not label:
        raise IntentError(f"{definition_path}: label must be a non-empty string")
    version_file, version_query = read_query(definition.get("version"), "version", directory)
    files = {"version": version_file}
    sources = definition.get("sources", {})
    if not isinstance(sources, dict):
        raise IntentError(f"{definition_path}: sources must be a table")
    source_queries = {}
    for adapter, file in sorted(sources.items()):
        if adapter not in ADAPTERS:
            raise IntentError(
                f"{definition_path}: sources.{adapter} is not one of {list(ADAPTERS)}"
            )
        files[adapter], source_queries[adapter] = read_query(file, f"sources.{adapter}", directory)
    shapes = Graph().parse(directory / SHAPES_FILE, format="turtle")
    focus = URIRef(f"{shape_graph(name)}#{definition.get('focus')}")
    if (focus, RDF.type, SH.NodeShape) not in shapes:
        raise IntentError(
            f"{definition_path}: focus names {focus}, which is not a node shape of {SHAPES_FILE}"
        )
    if (None, SH.sparql, None) in shapes:
        raise IntentError(
            f"{definition_path}: {SHAPES_FILE} states an sh:sparql constraint; an intent states "
            "each requirement as a property shape"
        )
    targeted = sorted(str(shape) for shape in targeted_shapes(shapes))
    if targeted:
        raise IntentError(
            f"{definition_path}: {SHAPES_FILE} gives {targeted} a target; a run targets only "
            "the focus shape, at the focus element"
        )
    property_shapes(shapes, focus)
    return IntentDefinition(name, label, shapes, focus, version_query, source_queries, files)


def shipped_definitions() -> dict[str, IntentDefinition]:
    """Return every intent Weft ships, by name.

    Raises:
        IntentError: A definition is malformed, as :func:`read_intent` states.
    """
    return {name: read_intent(name) for name in shipped_intents()}
