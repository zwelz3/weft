# 0025. The report graph states a trace dependency's kinds and names each element with a short name

- Status: proposed 2026-12-23, with every numbered choice under Decisions for the maintainer at its default
- Date: 2026-12-23
- Extends: [0016](0016-report-projection-graph.md), by two terms of the report graph, by the elements it names, and by one fact a report reads from the normative graph (item 5); the decision text of 0016 does not change

## Context

The queries of an intent read a ref's two projection graphs and the interiors of its source holons (decision [0010](0010-model-holon.md)). They do not read the normative graph, because decision 0016 keeps consumers from depending on the toolkit's vocabulary. A fact of the model that neither projection graph states is therefore absent from every intent, whatever its queries select.

An adopter defined intents of its own for elements linked by trace dependencies and found two such facts.

- A project can specialize `WeftProfile::Trace` to give its dependencies different meanings, for example `#blocks` and `#cites`. The report graph types each such dependency `proj:TraceDependency` and gives its ends, and holds no term for the metadata definition that annotates it. An intent cannot tell two dependencies of different kinds between the same two elements apart.
- The report graph names every requirement, concern, verification case, and part usage. An element of another kind, such as an item or an action, is named only as a satisfying element, an end of a trace dependency, or a usage a requirement constrains. An intent whose focus is an item with no link reports that the element has no name, although Weft resolved the element before the run. No report term states the definition that types an element.

The normative graph holds both facts. The toolkit exports `#blocks dependency a to b;` and `dependency a to b { @Blocks; }` as one structure, a metadata usage whose `annotatedElement` is the dependency.

## Decision

The report graph gains two properties, and a new query, `element-names.rq`, names more elements.

| Term | Kind | Domain | Range | Derived from |
|---|---|---|---|---|
| `proj:traceKind` | Object property | `proj:TraceDependency` | None declared | Each metadata definition that directly annotates the dependency and is `WeftProfile::Trace` or specializes it |
| `proj:definition` | Object property | None declared | None declared | Each `tk:definition` of an element the report graph names |
| `proj:shortName`, `proj:qualifiedName`, `proj:declaredName` | Datatype property, unchanged | None declared | `xsd:string` | As before, and also for each element that declares a short name and for each `proj:traceKind` value |

A dependency annotated by `WeftProfile::Trace` itself has that definition as its kind. Every trace dependency therefore has at least one kind, and a query of the kind needs no `OPTIONAL`.

Each value of the two properties is an IRI the normative graph already holds. A definition of the project or of a library package has the IRI minted under its owner's base, and a standard library definition has the `urn:uuid` IRI of OMG's identifier (decision [0009](0009-iri-bases.md)). The queries mint nothing (AGENTS.md rule 4), and neither property is emitted with a literal (rule 5).

`tk:definition` holds each definition the toolkit reports for a usage, declared on it or inherited from a feature it subsets, redefines, or references. `proj:definition` keeps the inherited ones, because an item that subsets a `Gap` item is a `Gap`, and an intent that selects the elements of a definition would otherwise miss it.

An element is named when it declares a short name. A model gives short names to the elements it refers to from outside, and the thread identifies a requirement by one (decision [0008](0008-requirement-stereotype.md)). The report graph reads names from the normative graph, which holds the elements of the project and of its library packages and only refers to the standard library, so no standard library element is named.

No class for a named element is added. `proj:definition` is found on the elements that carry a name, and each property that applies to usages of several kinds already declares no domain (decision 0016). [OQ15](../OPEN-QUESTIONS.md#oq15-versioning-of-the-projection-vocabulary) keeps `proj:Element` open.

## Decisions for the maintainer

Each item is the default this record takes.

1. The kind of contract increment. Is giving an existing name term to an element the report graph did not name before additive under decision [0020](0020-contract-version-states-compatibility.md)? Default: yes, 0.15.5. Alternative: no, 0.16.0. The two readings, the elements concerned, and the precedents are under The increment below.
2. The element that `proj:traceKind` states for a plain `#trace` dependency. Default: `WeftProfile::Trace`. Alternative: none, under which the absence of a kind means a plain trace.
3. The elements that are named. Default: those that declare a short name. Alternative: every member of a package that has a declared name.
4. The definitions that are named. Default: a definition that declares a short name, is a requirement, concern, or verification case definition, is a trace kind, or is an end of a trace dependency. Any other `proj:definition` value has no name, so an intent that selects elements by such a definition gives it a short name. A conjugated port definition cannot declare one: `port p : ~Plug;` has the definition `Plug::'~Plug'`, which stays unnamed when `Plug` declares a short name. Alternative: every `proj:definition` value the normative graph describes.
5. What a report does with the added names. Default: nothing. `weft report`, its comparison, and `weft docs` use only the names `labels.rq` gives, which are those of contract 0.15.4, and `weft.report.report_elements` reads from the normative graph which elements those are. Decision 0016 and DN7 of [docs/SPEC.md](../SPEC.md) keep reports from reading the normative graph and except only the comparison of architecture elements (R8.5), so this reading departs from them. The report graph cannot supply the fact, because it types neither a part usage without a stereotype nor a requirement definition. Alternative: a report uses every name and reads no normative graph. An element of another kind, such as a satisfied viewpoint, is then labeled by its short name in place of its IRI. The comparison then needs another rule for pairing, because an item or a part definition that shares the short name of a component would keep the component from being paired after its source file is renamed.

### The increment

Decision 0020 calls a change additive when every triple the previous version emitted is still emitted, "and every new triple uses a term the previous version did not emit or has as its subject a node the previous version did not emit". It adds that under this definition a query that names only terms of the previous version "returns its previous results, plus results about new nodes".

The `proj:traceKind` and `proj:definition` triples use new terms and are additive on any reading. The name triples use existing terms, so their subjects decide. The normative graph of 0.15.4 already emitted every subject. The two projection graphs of 0.15.4 already emitted these subjects, without a name:

- an element that declares a short name, carries `TraceLinks` metadata, and is of another kind than the ones `labels.rq` selects, such as an action, an item, a port, or a part definition (the widest class);
- a trace dependency, and a `#derivation` connection, that declares a short name;
- the original or the derived end of a derivation, when it is a short-named usage of another kind;
- a `proj:caseSubject` value of another kind, such as a port;
- a short-named viewpoint usage or definition that frames a concern;
- a short-named requirement usage of another metaclass, such as a viewpoint usage or a `satisfy requirement <'S'> s;`, that a `satisfy` names as its requirement or a case verifies;
- a metadata definition that specializes `Trace` and carries `TraceLinks` metadata, with or without a short name.

No node of these classes occurs in the F Prime model or in the profile corpus as `main` held it.

For additive, 0.15.5: no triple is removed and no term changes its meaning. A query that asks for a name of a node it selects by a class or a link keeps every row it had. In the projection graphs, which are the graphs an intent reads, most subjects are nodes 0.15.4 did not emit. The entry for 0.13.2 calls a change additive that described issues, whose IRIs 0.13.1 emitted only as the objects of trace links. The entry for 0.15.1 is a patch increment that decision 0020's definition did not cover, taken on the maintainer's ruling of 2026-12-18.

For not additive, 0.16.0: the definition's text speaks of nodes the previous version emitted, and 0.15.4 emitted every subject in the normative graph and the classes above in the projection graphs, so it does not hold on either reading. The entry for 0.15.0 is a minor increment because one node every normative graph already held gained triples under existing terms. The entry for 0.13.2 rests on its subjects being nodes 0.13.1 "emitted for no input", which is not so here. A query that names only terms of 0.15.4 can lose a row: `?element oslc_rm:trackedBy ?issue FILTER NOT EXISTS { ?element proj:shortName ?name }` no longer returns a short-named action. A count over a name grows, a shape that targets the subjects of a name gains focus nodes, and a shape that allows no name on a node can newly fail.

The choice has one mechanical consequence. With 0.16.0, Weft refuses each project intent that states a 0.15 version until the project restates its `contract` key. With 0.15.5, an intent that states an earlier 0.15 version is read unchanged.

## Consequences

An intent selects trace dependencies of one kind by the qualified name of the metadata definition, and it runs on an element that nothing links to with the element's names and definitions as content.

A query of the report graph that selects by a name term alone returns more elements, and one that selects the elements without a name returns fewer. The queries of the reports select by a class or a link. The comparison of two refs paired elements by every short name in the graph it read, and it now reads the names of item 5, so the output of `weft report`, of its comparison, and of `weft docs` does not change.

Every ref derived with the profile has the three names of `WeftProfile::Trace` in its report graph, because the definition declares the short name `trace`.

The profile corpus uses a specialization of `Trace` in both forms, holds an item that nothing links to, and defines the intent `prerequisites`, which reads the new terms (AGENTS.md rule 8).

## Alternatives considered

- `proj:traceKind` to each ancestor of the annotating definition as well. It lets a query ask for an intermediate kind without a hierarchy, and a reader can no longer tell which definition annotates the dependency. A second term can add it later.
- One property for all metadata on a dependency. It is wider than the kind of a trace, and the values of metadata features are a separate question.
- Two properties, one for the prefix form and one for the body form. The toolkit's export does not distinguish the forms, and they mean the same.
- The runner adding the focus element's names and definition to a run. No stored graph would change, and content would come from outside the intent's queries. The check that a query constructs each required term (R7.10 of [docs/SPEC.md](../SPEC.md)) would no longer cover every term a run can hold.
