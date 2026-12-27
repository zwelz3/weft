"""A holonic backend that holds some of its named graphs by reference, read-only."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from holonic import RdflibBackend
from holonic.exceptions import HolonicError
from rdflib import Dataset, Graph, URIRef
from rdflib.plugins.stores.memory import Memory
from rdflib.term import Node

# Provisional: zwelz3/weft#270 replaces this module by ``RdflibBackend.reference_graph``
# of the holonic release that ships it (zwelz3/holonic#165, zwelz3/holonic#167), whose
# names and behavior the public names here copy.


class ReadOnlyGraphError(HolonicError):
    """A write names a graph the backend holds by reference."""


class ReferencingStore(Memory):
    """An rdflib in-memory store that reads some of its contexts from graphs it does not own.

    A read of such a context, and a read of every context at once, reads the
    graph in place. A write to it raises :class:`ReadOnlyGraphError`. Removing
    the context drops the reference and leaves the graph as it is.
    """

    def __init__(self) -> None:
        super().__init__()
        self._referenced: dict[Node, tuple[Graph, Graph]] = {}

    def refer(self, context: Graph, graph: Graph) -> None:
        """Read ``context``, a graph of this store, from ``graph``."""
        self._referenced[context.identifier] = (context, graph)
        self.add_graph(context)

    def reference(self, identifier: Node) -> Graph | None:
        """Return the graph the context named ``identifier`` is read from, if it is referenced."""
        held = self._referenced.get(identifier)
        return None if held is None else held[1]

    def referenced(self) -> frozenset[str]:
        """Return the names of the contexts held by reference."""
        return frozenset(map(str, self._referenced))

    def refuse_write(self, identifier: Node) -> None:
        """Raise :class:`ReadOnlyGraphError` if ``identifier`` names a referenced context."""
        if identifier in self._referenced:
            raise ReadOnlyGraphError(f"{identifier} is held by reference and is read-only")

    def add(self, triple: Any, context: Any, quoted: bool = False) -> None:
        """Add ``triple`` to ``context``, which is no referenced context."""
        if context is not None:
            self.refuse_write(context.identifier)
        super().add(triple, context, quoted)

    def remove(self, triple_pattern: Any, context: Any = None) -> None:
        """Remove the matching triples of ``context``, or of every context for ``None``.

        Raises:
            ReadOnlyGraphError: ``context`` is referenced, or it is ``None``
                and a referenced graph holds a matching triple. Nothing is removed.
        """
        if context is not None:
            self.refuse_write(context.identifier)
        else:
            for identifier, (_, graph) in self._referenced.items():
                if triple_pattern in graph:
                    self.refuse_write(identifier)
        super().remove(triple_pattern, context)

    def remove_graph(self, graph: Graph) -> None:
        """Remove the context ``graph``, or drop its reference."""
        self._referenced.pop(graph.identifier, None)
        super().remove_graph(graph)

    def _contexts_of(self, triple: Any) -> Iterator[Any]:
        """Yield every context that holds ``triple``."""
        yield from super().contexts(triple)
        for context, graph in list(self._referenced.values()):
            if triple in graph:
                yield context

    def contexts(self, triple: Any = None) -> Any:
        """Return the contexts that hold ``triple``, or every context for ``None``."""
        if triple is None or triple == (None, None, None):
            return super().contexts(triple)
        return self._contexts_of(triple)

    def _triples_of_all_contexts(self, triple_pattern: Any) -> Iterator[Any]:
        """Yield each matching triple once, with every context that holds it."""
        for triple, _ in super().triples(triple_pattern, None):
            yield triple, self.contexts(triple)
        earlier: list[Graph] = []
        for _, graph in list(self._referenced.values()):
            for triple in graph.triples(triple_pattern):
                if any(super().triples(triple, None)) or any(triple in g for g in earlier):
                    continue
                yield triple, self.contexts(triple)
            earlier.append(graph)

    def triples(self, triple_pattern: Any, context: Any = None) -> Any:
        """Return the matching triples of ``context``, or of every context for ``None``, each
        with every context that holds it.
        """
        if context is None:
            return self._triples_of_all_contexts(triple_pattern)
        if context.identifier not in self._referenced:
            found = super().triples(triple_pattern, context)
            return ((triple, self.contexts(triple)) for triple, _ in found)
        _, graph = self._referenced[context.identifier]
        return ((triple, self.contexts(triple)) for triple in graph.triples(triple_pattern))

    def __len__(self, context: Any = None) -> int:
        """Return the number of triples of ``context``, or of the union of every context."""
        if context is None:
            return sum(1 for _ in self._triples_of_all_contexts((None, None, None)))
        graph = self.reference(context.identifier)
        return super().__len__(context) if graph is None else len(graph)


class ReferencingBackend(RdflibBackend):
    """holonic's in-memory backend, which can also hold a graph by reference, read-only.

    An operation that writes several graphs (an ``update``, an operation of
    ``HolonicDataset``, or rdflib's ``Dataset.addN`` and ``Dataset.parse``) is
    refused when it reaches the referenced one, and what it wrote to other
    graphs before stays.
    """

    def __init__(self) -> None:
        self._store = ReferencingStore()
        super().__init__(Dataset(store=self._store, default_union=True))

    def reference_graph(self, graph_iri: str, graph: Graph) -> None:
        """Hold ``graph`` as the named graph ``graph_iri`` in place, read-only.

        No triple is copied. Reads and queries return what they would return
        after ``put_graph(graph_iri, graph)``. ``graph`` stays the caller's,
        and the next read sees a triple the caller adds or removes. One graph
        may be referenced under several IRIs. ``delete_graph``, or
        ``DROP GRAPH`` in an ``update``, drops the reference and leaves
        ``graph`` as it is.

        No write through the backend changes ``graph``. ``put_graph``,
        ``post_graph``, and ``parse_into`` to ``graph_iri`` raise
        :class:`ReadOnlyGraphError`, and so does an ``update`` that would
        change it, with two exceptions: an operation with ``SILENT`` is ignored
        without a report, and ``LOAD`` raises the ``Exception`` rdflib raises
        for a file it cannot load.

        Args:
            graph_iri: The IRI of the named graph.
            graph: The graph to read.

        Raises:
            ValueError: The dataset holds triples in ``graph_iri``,
                ``graph_iri`` references another graph, or ``graph`` is a
                graph of this dataset. Nothing is changed.
        """
        if graph.store is self._store:
            raise ValueError(f"cannot reference a graph of the same dataset as {graph_iri}")
        identifier = URIRef(graph_iri)
        held = self._store.reference(identifier)
        if held is graph:
            return
        if held is not None or self.graph_exists(graph_iri):
            raise ValueError(
                f"{graph_iri} is already held by the dataset; delete it with delete_graph "
                "before referencing a graph under that IRI"
            )
        self._store.refer(Graph(store=self._store, identifier=identifier), graph)

    def read_only_graphs(self) -> frozenset[str]:
        """Return the IRIs of the graphs held by reference."""
        return self._store.referenced()

    def put_graph(self, graph_iri: str, g: Graph) -> None:
        """Replace the named graph ``graph_iri``, which is not held by reference."""
        self._store.refuse_write(URIRef(graph_iri))
        super().put_graph(graph_iri, g)

    def post_graph(self, graph_iri: str, g: Graph) -> None:
        """Add to the named graph ``graph_iri``, which is not held by reference."""
        self._store.refuse_write(URIRef(graph_iri))
        super().post_graph(graph_iri, g)

    def parse_into(self, graph_iri: str, data: str, format: str = "turtle") -> None:
        """Parse into the named graph ``graph_iri``, which is not held by reference."""
        self._store.refuse_write(URIRef(graph_iri))
        super().parse_into(graph_iri, data, format)

    def delete_graph(self, graph_iri: str) -> None:
        """Remove the named graph ``graph_iri``, or drop its reference."""
        if self._store.reference(URIRef(graph_iri)) is None:
            super().delete_graph(graph_iri)
        else:
            self.ds.remove_graph(self.ds.graph(URIRef(graph_iri)))
