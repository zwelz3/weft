# 0025. The report graph states a trace dependency's kinds and names each element with a short name

- Status: proposed 2026-12-23, with every numbered choice under Decisions for the maintainer at its default
- Date: 2026-12-23
- Extends: [0016](0016-report-projection-graph.md), by two terms of the report graph and by the elements `labels.rq` names; the decision text of 0016 does not change

## Context

The queries of an intent read a ref's two projection graphs and the interiors of its source holons (decision [0010](0010-model-holon.md)). They do not read the normative graph, because decision 0016 keeps consumers from depending on the toolkit's vocabulary. A fact of the model that neither projection graph states is therefore absent from every intent, whatever its queries select.

An adopter defined intents of its own for elements linked by trace dependencies and found two such facts.

- A project can specialize `WeftProfile::Trace` to give its dependencies different meanings, for example `#blocks` and `#cites`. The report graph types each such dependency `proj:TraceDependency` and gives its ends, and holds no term for the metadata definition that annotates it. An intent cannot tell two dependencies of different kinds between the same two elements apart.
- The report graph names every requirement, concern, verification case, and part usage. An element of another kind, such as an item or an action, is named only as a satisfying element, an end of a trace dependency, or a usage a requirement constrains. An intent whose focus is an item with no link reports that the element has no name, although Weft resolved the element before the run. No report term states the definition that types an element.

The normative graph holds both facts. The toolkit exports `#blocks dependency a to b;` and `dependency a to b { @Blocks; }` as one structure, a metadata usage whose `annotatedElement` is the dependency.

## Decision

The report graph gains two properties, and `labels.rq` names more elements.

| Term | Kind | Domain | Range | Derived from |
|---|---|---|---|---|
| `proj:traceKind` | Object property | `proj:TraceDependency` | None declared | Each metadata definition that directly annotates the dependency and is `WeftProfile::Trace` or specializes it |
| `proj:definition` | Object property | None declared | None declared | Each `tk:definition` of an element `labels.rq` names |
| `proj:shortName`, `proj:qualifiedName`, `proj:declaredName` | Datatype property, unchanged | None declared | `xsd:string` | As before, and also for each element that declares a short name and for each `proj:traceKind` value |

A dependency annotated by `WeftProfile::Trace` itself has that definition as its kind. Every trace dependency therefore has at least one kind, and a query of the kind needs no `OPTIONAL`.

Each value of the two properties is an IRI the normative graph already holds. A definition of the project or of a library package has the IRI minted under its owner's base, and a standard library definition has the `urn:uuid` IRI of OMG's identifier (decision [0009](0009-iri-bases.md)). The queries mint nothing (AGENTS.md rule 4), and neither property is emitted with a literal (rule 5).

An element is named when it declares a short name. A model gives short names to the elements it refers to from outside, and the thread identifies a requirement by one (decision [0008](0008-requirement-stereotype.md)). The report graph reads names from the normative graph, which holds the elements of the project and of its library packages and only refers to the standard library, so no standard library element is named.

No class for a named element is added. `proj:definition` is found on the elements that carry a name, and each property that applies to usages of several kinds already declares no domain (decision 0016). [OQ15](../OPEN-QUESTIONS.md#oq15-versioning-of-the-projection-vocabulary) keeps `proj:Element` open.

## Decisions for the maintainer

Each item is the default this record takes.

1. The kind of contract increment. Is giving an existing name term to an element the report graph did not name before additive under decision [0020](0020-contract-version-states-compatibility.md)? Default: yes, 0.15.5. Decision 0020 calls a new triple additive when it uses a new term or has as its subject a node the previous version did not emit. Read over the report graph, the subject is such a node, except where the report graph already held the element without a name, as it does a trace dependency that declares a short name. Read over the whole contract, no subject is, because the normative graph describes every element. Alternative: not additive, 0.16.0. Weft then refuses each project intent that states a 0.15 version until the project restates its `contract` key.
2. The element that `proj:traceKind` states for a plain `#trace` dependency. Default: `WeftProfile::Trace`. Alternative: none, under which the absence of a kind means a plain trace.
3. The elements that are named. Default: those that declare a short name. Alternative: every member of a package that has a declared name.
4. The definitions that are named. Default: a definition that declares a short name or is a trace kind. A `proj:definition` value that declares no short name has no name, so an intent that selects elements by such a definition gives it a short name. Alternative: every `proj:definition` value the normative graph describes.

## Consequences

An intent selects trace dependencies of one kind by the qualified name of the metadata definition, and it runs on an element that nothing links to with the element's names and definitions as content.

A query of the report graph that selects by a name term alone returns more elements. Every report Weft ships selects by a class or a link, so the output of `weft report` and `weft docs` does not change.

Every ref derived with the profile has the three names of `WeftProfile::Trace` in its report graph, because the definition declares the short name `trace`.

The profile corpus uses a specialization of `Trace` in both forms, holds an item that nothing links to, and defines the intent `prerequisites`, which reads the new terms (AGENTS.md rule 8).

## Alternatives considered

- `proj:traceKind` to each ancestor of the annotating definition as well. It lets a query ask for an intermediate kind without a hierarchy, and a reader can no longer tell which definition annotates the dependency. A second term can add it later.
- One property for all metadata on a dependency. It is wider than the kind of a trace, and the values of metadata features are a separate question.
- Two properties, one for the prefix form and one for the body form. The toolkit's export does not distinguish the forms, and they mean the same.
- The runner adding the focus element's names and definition to a run. No stored graph would change, and content would come from outside the intent's queries. The check that a query constructs each required term (R7.10 of [docs/SPEC.md](../SPEC.md)) would no longer cover every term a run can hold.
