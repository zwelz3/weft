# Model holon probe

[model_holon_probe.py](model_holon_probe.py) tests the holonic behaviors that decision 0010 depends on. It ran on 2026-11-29 with holonic 0.9.0.dev0 installed from commit `067f5ea2bdeeb2f7415593def90188b213d029f3`, Python 3.12, and the in-memory rdflib backend, and again on 2026-12-03 at `455071071bc574e434ddf49f1289ad6410d96038`, the merge of [zwelz3/holonic#62](https://github.com/zwelz3/holonic/pull/62), with Python 3.13. It ran again on 2026-12-05 at `e2ca3877f1031b1d0e0b6167064717b1e42c957d`, the merge of [zwelz3/holonic#80](https://github.com/zwelz3/holonic/pull/80), with Python 3.13, and printed the output recorded at `4550710` for behaviors 1 to 16. The same day the probe gained behaviors 17 to 19, for [zwelz3/weft#75](https://github.com/zwelz3/weft/issues/75), and its output at `e2ca387` is recorded below. It ran again on 2026-12-05 at `48e4778be2fd8700cf7b0c6fba3b6d73b0966f8d`, the merge of [zwelz3/holonic#82](https://github.com/zwelz3/holonic/pull/82), with Python 3.13, and printed the output recorded at `e2ca387` for behaviors 1 to 19. It ran again on 2026-12-06 at `d82da73a7659b22f321cf8cc95a027d26198200b`, the merge of [zwelz3/holonic#100](https://github.com/zwelz3/holonic/pull/100), with Python 3.13, after a change to its script for behavior 17, and its output there is recorded below. It ran again on 2026-12-07 at `4bb7e466aa7689faaa77a2462be4f12fb39ec578`, the merge of [zwelz3/holonic#104](https://github.com/zwelz3/holonic/pull/104), with Python 3.13, and printed the output recorded at `d82da73`. It ran again on 2026-12-11 with the holonic 0.9.0 release from PyPI, with Python 3.13, after behavior 18 gained three cases that state the chain in the registry, in holonic's ontology graph `urn:holonic:ontology:cga`, and across the two, and its output there is recorded below. At `4bb7e46` those three cases print the same lines as at 0.9.0.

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

Behaviors 14 to 16 exist only at this commit. They declare one portal template per version, offered by the aggregate and written to `urn:probe:model/boundary`, a graph registered on no holon (line 10), each serving one capability, and traverse one of them into an ephemeral working holon.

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

## Output at `e2ca387`

Behaviors 17 to 19 exist only at this commit. Behavior 17 offers templates from the model holon, written to `urn:probe:model/boundary` as in behaviors 14 to 16, that are marked `cga:isTraversable false`, marked with the string `"false"`, typed `cga:SealedPortal`, or typed a subclass of it, and validates the registry graph against holonic's `cga-shapes.ttl`, listing the messages of results with Violation severity. Behavior 18 types a portal from a version holon to a working holon with a class whose `rdfs:subClassOf` chain to `cga:SealedPortal` is stated directly, in two steps in one named graph, or in two steps across two named graphs. Behavior 19 removes the holon that offers two templates. A `None` after `traverse_template` or `traverse` means the traversal ran.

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
17 traverse_template, template with isTraversable false: SealedPortalError naming closed-status work interior: [] templates serving the intent: ['closed-status'] registry violations: []
17 traverse_template, template with isTraversable "false" as a string: None work interior: ['flow=10', 'label=Pump'] registry violations: ['isTraversable must be an xsd:boolean; only the boolean false blocks traversal.']
17 template typed SealedPortal, registry violations: ['PortalTemplate must not be typed a portal (cga:Portal, cga:TransformPortal, cga:IconPortal, or cga:SealedPortal).']
17 template typed a subclass of SealedPortal, registry violations: [] traverse_template: SealedPortalError naming withheld-status
18 portal typed a subclass of SealedPortal, direct: find_path None traverse: SealedPortalError naming withheld work interior: []
18 portal typed a subclass of SealedPortal, chain in one graph: find_path None traverse: SealedPortalError naming withheld work interior: []
18 portal typed a subclass of SealedPortal, chain across two graphs: find_path ['withheld'] traverse: None work interior: ['flow=10', 'label=Pump']
19 templates serving the intent after remove_holon(model): [] graphs typing a template: [] version holons kept: ['v1', 'v2']
```

## Reading at `e2ca387`

Lines 1 to 16 are as at `4550710`.

The first line 17 shows that a template marked `cga:isTraversable false` is refused with `SealedPortalError` naming it, injects nothing, still serves its capability, and draws no Violation from holonic's shapes on the registry ([zwelz3/holonic#80](https://github.com/zwelz3/holonic/pull/80)). The second shows that the string `"false"` does not suspend a template, and that `cga:IsTraversableShape` reports it. The third shows that a template typed `cga:SealedPortal` is a Violation of `cga:PortalTemplateShape`. The fourth shows that `traverse_template` refuses a template typed a subclass of `cga:SealedPortal`, which no shape reports on the registry, because `cga:PortalTemplateShape` lists the four portal classes by name and the registry holds no `rdfs:subClassOf` triple. The probe validates only the registry and prints only Violations. Validated outside the probe together with a graph that holds the subclass axiom, the template is a focus node of `cga:SealedPortalShape`, which reports a Warning on its `cga:constructQuery` and no Violation.

The lines numbered 18 show that `find_path` and `traverse` treat the portal as sealed when one named graph states the whole chain, directly or in two steps, and as open when the two steps are stated in two graphs ([zwelz3/holonic#79](https://github.com/zwelz3/holonic/pull/79)).

Line 19 shows that removing the offering holon removes both templates from every graph and keeps their source holons. `remove_holon` finds the templates through the registry's `cga:offersTemplate` triples ([zwelz3/holonic#80](https://github.com/zwelz3/holonic/pull/80)).

## Output at `d82da73`

At this commit `add_portal_template` refuses a `cga:isTraversable` value that is not an `xsd:boolean` ([zwelz3/holonic#97](https://github.com/zwelz3/holonic/pull/97)), so the unchanged script raised `ValueError` at the second template of behavior 17 and printed nothing after the first line 17. The script now prints the refusal, adds that template without the value, and writes `cga:isTraversable "false"` on it with an update to `urn:probe:model/boundary` and to the registry, the two graphs `add_portal_template` wrote the value to at `e2ca387`. Behavior 17 gains two lines. One adds a portal marked with the string `"false"` through `add_portal`. The other validates the registry together with the graph that holds the subclass axiom, for the template typed a subclass of `cga:SealedPortal`. At `48e4778` the changed script prints the output recorded at `e2ca387` with three lines added: `add_portal_template` and `add_portal` write the string `"false"`, and the registry and the axiom graph together draw no Violation.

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
17 traverse_template, template with isTraversable false: SealedPortalError naming closed-status work interior: [] templates serving the intent: ['closed-status'] registry violations: []
17 add_portal_template, isTraversable "false" as a string raises: ValueError
17 traverse_template, template with isTraversable "false" as a string: SealedPortalError naming text-status work interior: [] registry violations: ['isTraversable must be an xsd:boolean; any value other than the boolean true blocks traversal.']
17 add_portal, isTraversable "false" as a string raises: ValueError
17 template typed SealedPortal, registry violations: ['PortalTemplate must not be typed a portal (cga:Portal, cga:TransformPortal, cga:IconPortal, or cga:SealedPortal).']
17 template typed a subclass of SealedPortal, registry violations: [] traverse_template: SealedPortalError naming withheld-status
17 template typed a subclass of SealedPortal, registry and axiom graph violations: ['PortalTemplate must not be typed a subclass of cga:SealedPortal or cga:IconPortal; traverse_template refuses it.']
18 portal typed a subclass of SealedPortal, direct: find_path None traverse: SealedPortalError naming withheld work interior: []
18 portal typed a subclass of SealedPortal, chain in one graph: find_path None traverse: SealedPortalError naming withheld work interior: []
18 portal typed a subclass of SealedPortal, chain across two graphs: find_path ['withheld'] traverse: None work interior: ['flow=10', 'label=Pump']
19 templates serving the intent after remove_holon(model): [] graphs typing a template: [] version holons kept: ['v1', 'v2']
```

## Reading at `d82da73`

Lines 1 to 16, the line 17 for the template marked `false`, the two lines 17 for the templates typed `cga:SealedPortal` and a subclass of it, and lines 18 and 19 are as at `e2ca387`.

The second line 17 shows that `add_portal_template` raises `ValueError` for a template marked with the string `"false"`. The third line 17 shows that the same template, marked by an update, is refused by `traverse_template` with `SealedPortalError` naming it and injects nothing, because traversal is blocked by any `cga:isTraversable` value other than the boolean `true` ([zwelz3/holonic#97](https://github.com/zwelz3/holonic/pull/97)). `cga:IsTraversableShape` still reports the value as a Violation, with a message that names that rule. The fourth line 17 shows that `add_portal` raises `ValueError` for a portal marked with the string `"false"`.

The registry alone still draws no Violation for the template typed a subclass of `cga:SealedPortal`, because it holds no `rdfs:subClassOf` triple. The last line 17 shows that the registry and the graph that holds the subclass axiom, validated together, draw a Violation of `cga:PortalTemplateShape` ([zwelz3/holonic#91](https://github.com/zwelz3/holonic/pull/91)). The probe prints only Violations; `cga:SealedPortalShape` also reports a Warning on the template's `cga:constructQuery`.

## Output at 0.9.0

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
17 traverse_template, template with isTraversable false: SealedPortalError naming closed-status work interior: [] templates serving the intent: ['closed-status'] registry violations: []
17 add_portal_template, isTraversable "false" as a string raises: ValueError
17 traverse_template, template with isTraversable "false" as a string: SealedPortalError naming text-status work interior: [] registry violations: ['isTraversable must be an xsd:boolean; any value other than the boolean true blocks traversal.']
17 add_portal, isTraversable "false" as a string raises: ValueError
17 template typed SealedPortal, registry violations: ['PortalTemplate must not be typed a portal (cga:Portal, cga:TransformPortal, cga:IconPortal, or cga:SealedPortal).']
17 template typed a subclass of SealedPortal, registry violations: [] traverse_template: None
17 template typed a subclass of SealedPortal, registry and axiom graph violations: ['PortalTemplate must not be typed a subclass of cga:SealedPortal or cga:IconPortal; traverse_template refuses it.']
18 portal typed a subclass of SealedPortal, direct: find_path ['withheld'] traverse: None work interior: ['flow=10', 'label=Pump']
18 portal typed a subclass of SealedPortal, chain in one graph: find_path ['withheld'] traverse: None work interior: ['flow=10', 'label=Pump']
18 portal typed a subclass of SealedPortal, chain across two graphs: find_path ['withheld'] traverse: None work interior: ['flow=10', 'label=Pump']
18 portal typed a subclass of SealedPortal, chain in the registry: find_path None traverse: SealedPortalError naming withheld work interior: []
18 portal typed a subclass of SealedPortal, chain in the ontology graph: find_path None traverse: SealedPortalError naming withheld work interior: []
18 portal typed a subclass of SealedPortal, chain across the registry and the ontology graph: find_path ['withheld'] traverse: None work interior: ['flow=10', 'label=Pump']
19 templates serving the intent after remove_holon(model): [] graphs typing a template: [] version holons kept: ['v1', 'v2']
```

## Reading at 0.9.0

Lines 1 to 16, every line 17 except the `traverse_template` result for the template typed a subclass of `cga:SealedPortal`, the line 18 for the chain across two graphs, and line 19 are as at `d82da73`.

holonic 0.9.0 honors a subclass of `cga:SealedPortal` only when the registry or holonic's ontology graph `urn:holonic:ontology:cga` states the whole `rdfs:subClassOf` chain from the portal's or template's type (holonic R4.8). The probe states the chain in its own vocabulary graph, so `traverse_template` injects through the template typed a subclass of `cga:SealedPortal` in line 17, and in the first two lines 18 `find_path` returns a path through the portal and `traverse` injects through it. The fourth and fifth lines 18 state the same chain in the registry and in `urn:holonic:ontology:cga`, and the portal is refused. The last line 18 splits the chain between the two graphs, and the portal is traversed.
