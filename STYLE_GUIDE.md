# Style guide

## Python

The baseline is [PEP 8](https://peps.python.org/pep-0008/), enforced by ruff with a line length of 100, and typing checked by mypy with untyped definitions disallowed outside the tests.

- Names say what a function does and to what: `derive_normative_graph(model)` rather than `derive(m)`. A flag that selects between behaviors is an `Enum` rather than a string or a boolean.
- A function that hands structured data back returns a dataclass or a typed mapping, not a tuple.
- Emptiness is tested by truthiness (`if members:`), zero and `None` explicitly (`if count == 0:`, `if value is None:`).
- A mutable default argument is `None`, replaced in the body.
- Comprehensions, `enumerate`, and `zip` replace index arithmetic.
- Comments follow AGENTS.md rule 14, and docstrings follow the Google convention and state the contract.

## RDF

- Every IRI Weft mints follows `docs/graph-contract.md`, under a namespace its owner controls (AGENTS.md rule 4). Until the domain for Weft's own vocabulary is chosen ([zwelz3/weft#15](https://github.com/zwelz3/weft/issues/15)), its terms use an example namespace and are labeled draft.
- A property's range is decided before it is emitted, and an object property is never emitted as a literal (AGENTS.md rule 5).
- Turtle files use prefixes for every namespace they use, one subject block per resource, and predicates in a stable order, so a regenerated file diffs only where its content changed.
- SPARQL queries name the graphs they read and live in `.rq` files beside the code that runs them, not in Python strings, when they are part of the graph contract.

## Prose

The Style section of [AGENTS.md](AGENTS.md) governs documentation, decision records, issues, and pull request descriptions.
