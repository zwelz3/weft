# Model holon probe

[model_holon_probe.py](model_holon_probe.py) tests the holonic behaviors that decision 0010 depends on. It ran on 2026-11-29 with holonic 0.9.0.dev0 installed from commit `067f5ea2bdeeb2f7415593def90188b213d029f3`, Python 3.12, and the in-memory rdflib backend, and again on 2026-12-03 at `455071071bc574e434ddf49f1289ad6410d96038`, the merge of [zwelz3/holonic#62](https://github.com/zwelz3/holonic/pull/62), with Python 3.13. It ran again on 2026-12-05 at `e2ca3877f1031b1d0e0b6167064717b1e42c957d`, the merge of [zwelz3/holonic#80](https://github.com/zwelz3/holonic/pull/80), with Python 3.13, and printed the output recorded at `4550710`.

Behaviors 1 to 9 use an aggregate holon (`cga:AggregateHolon`) with version holons as `cga:memberOf` members. Each version's interior states a flow value and a label for one subject; the label is the same in every version. One boundary graph with a `sh:maxCount 1` shape on the flow is registered on every holon. Each version has a portal into the aggregate whose CONSTRUCT copies every triple it reads.

## Output at `067f5ea`

```
1 shared boundary conforms on v1, v2: True True
2 after traversals from v1 and v2: ['flow=10', 'flow=20', 'label=Pump'] conforms: False
3 after rolling back v1: ['flow=20']
4 derivation_chain after the rollback: ['urn:probe:v1', 'urn:probe:v2']
5 activity recorded without agent_iri: False
6 cleared, then traversed from v2 with the same projection: []
6 cleared and hash deleted, then traversed: ['flow=10', 'label=Pump']
7 sourceLayer unset, source has a projection: ['projected=yes']
7 sourceLayer <urn:holonic:ontology:InteriorRole>, source has a projection: ['flow=10', 'label=Pump']
8 shared boundary triples after remove_holon(v1): 0
9 rollback after the source changed in place: ['flow=10']
10 graphs holding the model holon's icon portal: ['urn:holarchy:registry', 'urn:probe:model/boundary'] model conforms: True
11 traverse an icon portal raises: ValueError
12 find_path v1 to work: ['closed'] v1 to hop: ['sealed']
13 traverse a portal with isTraversable false: ['flow=10', 'label=Pump']
```

## Reading at `067f5ea`

Line 3 has lost the label, which version 2 also carries, because the rollback removes what version 1's portal projects and does not track which traversal supplied a triple.

Line 6 is empty because both versions project the same triples and `traverse` skipped injection on the stored `cga:lastProjectionHash`, which clearing the interior had left in place.

In line 9, version 1's interior changed its flow from 10 to 30 after the traversal. The rollback removed the label and the flow of 30, which the target did not hold, and left the flow of 10.

Lines 2, 3, 6, and 9 are why the first revision of decision 0010 needed a refresh that clears the interior and deletes the hash, and why the revised record assembles a fresh working holon for each run instead of refreshing one.

Behaviors 10 to 13 use a model holon with an icon portal to its version holon, and a working holon reachable from the version holon through a portal marked `cga:isTraversable false` and, by a second route, through a sealed portal. In line 10 the model holon's registered boundary is the shared policy graph, and `add_portal` wrote the portal to `urn:probe:model/boundary`, a graph registered on no holon. Lines 12 and 13 show that neither path finding nor traversal reads `cga:isTraversable`, and that `find_path` returns a path whose only portal is sealed.

## Output at `4550710`

Behaviors 14 to 16 exist only at this commit. They declare one portal template per version in the aggregate's boundary, each serving one capability, and traverse one of them into an ephemeral working holon.

```
1 shared boundary conforms on v1, v2: True True
2 after traversals from v1 and v2: ['flow=10', 'flow=20', 'label=Pump'] conforms: False
3 after rolling back v1: ['flow=20']
4 derivation_chain after the rollback: ['urn:probe:v1', 'urn:probe:v2']
5 activity recorded without agent_iri: False
6 cleared, then traversed from v2 with the same projection: []
6 cleared and hash deleted, then traversed: ['flow=10', 'label=Pump']
7 sourceLayer unset, source has a projection: ['projected=yes']
7 sourceLayer <urn:holonic:ontology:InteriorRole>, source has a projection: ['flow=10', 'label=Pump']
8 shared boundary triples after remove_holon(v1): 5
9 rollback after the source changed in place: ['flow=10']
10 graphs holding the model holon's icon portal: ['urn:holarchy:registry', 'urn:probe:model/boundary'] model conforms: True
11 traverse an icon portal: returned, v1 interior ['flow=10', 'label=Pump']
12 find_path v1 to work: None v1 to hop: None
13 traverse a portal with isTraversable false raises: SealedPortalError
14 traverse_template v1 into work: ['flow=10', 'label=Pump'] plan: ['v1-status'] v1 boundary triples before, after: 5 5
15 templates serving the intent after remove_holon(work): ['v1-status', 'v2-status']
16 templates serving the intent after remove_holon(v1): ['v2-status']
```

## Reading at `4550710`

Lines 1 to 7, 9, and 10 are unchanged. The four changed lines follow from the holonic pull requests for issues 58 and 59.

Line 8 keeps the shared boundary's five triples, because `remove_holon` deletes a layer graph only when no other holon registers it ([zwelz3/holonic#62](https://github.com/zwelz3/holonic/pull/62)).

Line 11 returns instead of raising, and the version holon's interior is unchanged: an icon portal yields an empty projection ([zwelz3/holonic#61](https://github.com/zwelz3/holonic/pull/61)).

Line 12 shows that `find_path` finds no route whose only portal is closed or sealed, and line 13 that `traverse` raises `SealedPortalError` for a portal declaring `cga:isTraversable false` ([zwelz3/holonic#61](https://github.com/zwelz3/holonic/pull/61)). The probe's script now reports a `None` from `find_path` and an error from `traverse` instead of failing on them.

Line 14 shows that a template traversal injects into the working holon, records the template as the plan of the activity, and writes nothing to the source holon's boundary graph ([zwelz3/holonic#64](https://github.com/zwelz3/holonic/pull/64)). Line 15 shows that removing the working holon leaves both templates, which a query by capability still finds. Line 16 shows that removing a version holon removes the template whose source it is and keeps the other.
