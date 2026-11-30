# 0010. The model holon describes a model and the paths to the data its processes need

- Status: accepted
- Date: 2026-11-27, revised and accepted 2026-11-30

## Context

Decision 0003 makes each model version a holon, and OQ3 makes each ref (a branch head or a baseline) such a version holon and the current version a recorded ref. No holon stands for the model across its versions, so a consumer that needs "the model" (a report, an agent, a link from an issue tracker) addresses a version holon, and the holon it must address changes whenever the current ref changes.

A process carried out on a model (a verification status review, an interface change assessment, a baseline review) needs model data and data held elsewhere: test results from CI, ticket state from an issue tracker, a margin from a workbook. Trace links (decision 0001, the profile brief) state that an element relates to an external artifact. They do not state how the artifact's data is obtained, how it is reshaped into terms the process uses, or which of it the process needs. A consumer that dereferences every link collects by reachability, which gathers more than a process needs and gives no test of when enough has been gathered. Hydra, VoID, and TREE describe how to fetch linked data, and ODRL's purpose constraints govern access by stated purpose; none of them states what a process requires.

holonic, at the commit decision 0003 pins, supplies most of the parts for describing collection and none for tying it to a purpose:

- A portal is stored in its source holon's boundary graph and in the registry. `cga:TransformPortal` carries a CONSTRUCT query, `cga:IconPortal` declares a relationship for navigation without carrying data, and `cga:SealedPortal` declares a relationship whose traversal is blocked. `cga:isTraversable` records whether a portal is open.
- `cga:Capability` is a service a holon offers, with `cga:requiresInput` and `cga:producesOutput` whose range is left open for a SHACL shape or a class.
- No term links a portal to the capability it serves.
- `find_path` is a breadth-first search over every registered portal, and `traverse` reads neither the portal's type beyond `cga:SealedPortal` nor `cga:isTraversable`.

A probe on holonic `067f5ea`, [spike/holons/model_holon_probe.py](../../spike/holons/model_holon_probe.py) with its output in [spike/holons/model-holon-probe.md](../../spike/holons/model-holon-probe.md), found thirteen behaviors this record depends on:

1. A boundary graph registered on several holons, by passing its IRI to `add_boundary`, validates each of them.
2. A traversal adds to the target's interior; after traversals from two versions, the target held both versions' values and failed a `sh:maxCount 1` shape.
3. `rollback_traversal` re-runs the portal's CONSTRUCT against the source's current state and removes the result, including triples another traversal also supplied.
4. `derivation_chain` still lists a source after its traversal is rolled back.
5. `traverse` records a provenance activity only when it is given `agent_iri`.
6. With `agent_iri`, `traverse` skips injection when the projection's hash equals the `cga:lastProjectionHash` stored in the target's context graph, and clearing the interior leaves that hash in place.
7. A portal without `cga:sourceLayer` reads the source's projection graphs when the source has any, and a portal with `cga:sourceLayer cga:InteriorRole` reads its interior graphs.
8. `remove_holon` deletes the contents of every layer graph registered on the holon, including a boundary graph another holon shares.
9. After the source changed in place, a rollback of its earlier traversal left the superseded value and removed the triple the two states share.
10. `add_portal` writes the portal to `{source}/boundary` unless a graph IRI is given, whether or not that graph is a registered boundary of the source holon.
11. `traverse` on a `cga:IconPortal` raises `ValueError`, while the ontology states that its traversal returns an empty projection.
12. `find_path` returns paths through a `cga:SealedPortal` and through a portal with `cga:isTraversable false`.
13. `traverse` injects through a portal with `cga:isTraversable false`.

## Decision

### The model and its holon

One model is one Weft project configuration, the configuration decision 0009 places the project's IRI base in. Each model has one model holon, typed `cga:IndexHolon` and `cga:PersistentHolon` and minted under the project's base. Each version holon is `cga:memberOf` its model holon.

| Holon layer | Content of the model holon |
|---|---|
| Interior | The model's description: its project and repository, its recorded refs with the commit each resolved to at the last derivation, which ref is current, and one `cga:Capability` per intent the model offers |
| Boundary | Shapes for that description, and the portals whose source is the model holon, written to the registered boundary graph by IRI (behavior 10) |
| Projection | A summary for consumers: the model's name, the current ref, and the intents it offers |
| Context | Membership of the version holons and the provenance of each derivation |

Every triple in the model holon derives from the project configuration, the intent definitions, and the version holons, all of which are in git. Nothing is authored in the store (AGENTS.md rule 1).

### References to versions

The recorded refs are git branches and tags named in the project's Weft configuration, and the configuration marks one of them current. Weft resolves each ref to a commit from the checkout at derivation and keeps no ref state outside git and that configuration. Baselines are tags, so they are created, reviewed, and protected with the tools a team already uses for git. The configuration records the commit of each baseline tag, and derivation fails when the tag resolves to another commit, because a moved tag would otherwise change a baseline's content without a reviewed change.

A version holon is minted per recorded ref, from the ref's name, as OQ3 states. Its context records the commit the ref resolved to at derivation, and every run of an intent copies that commit into its provenance, so a result names the state it read and not only the ref.

The model holon has one `cga:IconPortal` to the version holon of each recorded ref, labeled with the ref's name, and one model holon covers every recorded ref. Changing which ref is current rewrites one statement in the model holon's interior. Moving a ref re-derives that ref's version holon in place, under the same IRI, so the portal to it does not change. No model data is copied into the model holon.

### References to other sources

Each source an adapter covers is a holon of its own (decision 0003), and the project configuration names the source holons the model draws on. The model holon has one `cga:IconPortal` to each of them. The configuration that maps a trace-link key kind to a base IRI (the profile brief) also names, for each key kind, the source holon holding the data that kind of key identifies, so a trace link on an element leads to the source holon its target is read from.

### Intents

An intent is a SHACL shape graph stating what a consumer must hold to carry out one process. Its definition is kept in git, in the project or in a library Weft ships, and consists of the shape graph and one CONSTRUCT query per input. The inputs are the version holon of the ref the consumer selects and the source holons the intent names. The model holon states each intent as a `cga:Capability` whose `cga:producesOutput` is the shape graph and whose `cga:requiresInput` values are the source holons.

A run of an intent proceeds in five steps.

1. The consumer selects an intent and a ref.
2. Weft creates a working holon typed `cga:EphemeralHolon` and `cga:AggregateHolon`, and registers a copy of the intent's shape graph as its boundary.
3. Weft registers one `cga:TransformPortal` per input, from the input holon to the working holon, carrying the intent's query for that input.
4. Weft traverses each portal with an agent IRI minted under the project's base, so each traversal has a provenance record (behavior 5).
5. Weft validates the working holon's membrane, and conformance means the collection is complete for that intent.

The working holon is created for one run and removed after it, together with the portals registered for it. It receives one traversal per input and is never refreshed, so the additive traversal and the rollback behaviors (2, 3, 6, 9) do not arise. The shape graph is copied rather than registered by IRI because removing the working holon would otherwise delete the shared intent shape (behavior 8).

### Guidance, not enforcement

At tier 0, portals and intents direct a consumer and do not control it; nothing prevents a reader of the checkout from opening a source directly. `cga:SealedPortal` and `cga:isTraversable` are declarations, and Weft checks both before it traverses, because holonic does not (behaviors 12 and 13). Enforcement by a service that mediates access is a tier 1 question, and [docs/plans/intent-enforcement-spike.md](../plans/intent-enforcement-spike.md) states the research spike that precedes any decision on it.

## Consequences

Consumers address the model holon, whose IRI does not change when the current ref does. A query about one ref, or a comparison of two, addresses version holons through the scoped query helper ([zwelz3/holonic#52](https://github.com/zwelz3/holonic/issues/52)), and two members of one model holon are two versions of one model, which gives that issue's open question a structural test.

Validating the model holon validates the model's description and its paths, not the model; validating a ref validates its version holon. Validation traverses nothing, so it needs no network access (AGENTS.md rule 9).

Every property an intent shape requires at Violation severity is produced by one of the intent's queries from the inputs it names, and the test suite asserts this per intent, by the same reasoning as AGENTS.md rule 7. Every intent Weft ships is run against a model in this repository (rule 8), and [docs/plans/intent-examples.md](../plans/intent-examples.md) states the first set of example intents for model-based systems engineering.

An intent whose inputs are in the checkout (the version holons, the git history, CI results committed or produced by the CI run, a workbook in the repository) runs at tier 0. An intent that reads a server, such as an issue tracker, is a tier 1 addition.

The model holon holds no copy of a version, so the replace-mode traversal, the boundary replacement, the empty window during a refresh, and the second copy of the current ref that the first revision of this record required do not arise.

holonic requires four enhancements, each a holonic issue:

- a term that links a portal, or a capability's input, to the capability it serves ([zwelz3/holonic#57](https://github.com/zwelz3/holonic/issues/57));
- `find_path` and `traverse` that respect `cga:SealedPortal` and `cga:isTraversable`, and an `cga:IconPortal` traversal that returns an empty projection as the ontology states ([#58](https://github.com/zwelz3/holonic/issues/58));
- a `remove_holon` that keeps the contents of a graph another holon also registers, which pruning old version holons also needs ([#59](https://github.com/zwelz3/holonic/issues/59));
- a capability input stated as a portal template whose target is bound per run, so a run registers no portals on the source holons' boundaries ([#60](https://github.com/zwelz3/holonic/issues/60)).

Until the second exists, Weft checks the portal type and `cga:isTraversable` itself. Until the fourth exists, each run writes portals into the source holons' boundary graphs and removes them after the run, so two concurrent runs against one store see each other's portals.

The IRIs of the model holon, the version holons, the portals the model holon owns, the capabilities, and the intent shape graphs join the graph contract ([docs/graph-contract.md](../graph-contract.md)), so a change to how they are minted is a data migration (AGENTS.md rule 3); the graph contract states the patterns, and the Weft terms among them wait on [zwelz3/weft#15](https://github.com/zwelz3/weft/issues/15). Working holons and their portals exist for one run, so their IRIs stay outside the graph contract and thread links do not point at them. Provenance activities carry IRIs that holonic mints under `urn:prov:traversal:`, a namespace Weft does not control, so they stay outside the graph contract too (rule 4).

The statements that name the current ref, label a portal with its ref, and record a ref's resolved commit need terms in Weft's own vocabulary, whose domain waits on [zwelz3/weft#15](https://github.com/zwelz3/weft/issues/15).

On a persistent store (the Fuseki backend), re-deriving a version holon in place replaces its interior graphs by graph replacement, not by traversal. Data a portal had carried into the version holon from a source is removed by the replacement and is traversed again, after the stored projection hash is deleted (behavior 6). A reader sees a partial version holon during the replacement unless the replacement is one SPARQL update. At tier 0 the rdflib store is built for each run, so neither condition arises.

A version holon's IRI identifies a ref, and its content is the state of the commit recorded in its context. Renaming a branch changes the IRI of its version holon, which is a data migration for anything that links to it (AGENTS.md rule 3), so a link that must survive a rename points at the model holon or at a baseline tag. Removing a ref from the configuration removes its version holon, which deletes the boundary graphs it shares with the other version holons (behavior 8) until holonic's removal is fixed.

Decision 0003 and OQ3 refer to the model holon this record defines. Portals that carry a source's records into a version holon for validation against derived shapes (decision 0003, OQ6, spike step 7) are unchanged by this record.

## Open points

- How intent definitions are authored, how a query is matched to the shape it serves, and how a consumer without an intent definition discovers what to collect (OQ17).

## Alternatives considered

| Option | Holon consumers address | Carries paths to other sources | Work on a change of the current ref | holonic changes | Stale or partial reads | Copies of model data |
|---|---|---|---|---|---|---|
| Model holon describing the model and its paths (this decision) | The model holon | Yes | Rewrite one statement | Four, none needed for tier 0 | None | None |
| Model holon holding the current ref (first revision) | The model holon | No | Clear the interior and the projection hash, then traverse | Replace-mode traversal with a hash reset, boundary replacement | After a ref change until its refresh, and during the refresh | One |
| Model holon with an empty interior | The current ref's version holon | No | Update the recorded ref and re-register portals | None | None | None |
| Current-ref pointer, no model holon | The current ref's version holon | No | Update the configuration and re-register portals | None | None | None |
| Model holon holding every version | The model holon | No | Traverse the new ref | None | After a ref change until its traversal | Every version |

A model holon holding the current ref, typed `cga:AggregateHolon`. This was the first revision of this record. Its interior gave consumers one fixed holon to query and to target with portals, at the cost of a refresh on every ref change, two holonic enhancements, a window in which the interior is empty, and a second copy of the current ref. Rejected because the consumers it served query a ref, which a version holon reached through the model holon answers, and because it carried no paths to the data outside the model that a process needs.

A model holon with an empty interior, used only for membership. Rejected because it leaves each consumer to find the current version holon and every other source itself. This decision keeps its membership and adds the description and the paths.

A current-ref pointer in configuration with no model holon. Rejected for the same reason, and because it records no membership in the graph.

A model holon holding every version. Rejected because it is the merged validation OQ3 rules out; in the probe the target failed its membrane as soon as it held two versions (behavior 2).

A version holon minted per resolved commit. Its content never changes, so a link to it always denotes one state, and it needs no re-derivation in place. Rejected because every move of a ref mints a new holon and repoints a portal, old version holons accumulate until holonic's removal stops deleting shared boundary graphs (behavior 8), and the state a run read is already named by the commit recorded in its provenance.

An intent as a named process, a `cga:BusinessProcess` with a `cga:gateCondition`. Rejected because a gate condition is free text that holonic does not evaluate, so it gives no test of when a collection is complete, while a shape gives that test through membrane validation.

Collection by following every trace link from the model. Rejected because it gathers what is reachable rather than what a process needs, and nothing in it states when the collection is complete.
