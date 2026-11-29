# Model holon probe

[model_holon_probe.py](model_holon_probe.py) tests the holonic behaviors that decision 0010 depends on. It ran on 2026-11-29 with holonic 0.9.0.dev0 installed from commit `067f5ea2bdeeb2f7415593def90188b213d029f3`, Python 3.12, and the in-memory rdflib backend.

The fixture is an aggregate holon (`cga:AggregateHolon`) with version holons as `cga:memberOf` members. Each version's interior states a flow value and a label for one subject; the label is the same in every version. One boundary graph with a `sh:maxCount 1` shape on the flow is registered on every holon. Each version has a portal into the aggregate whose CONSTRUCT copies every triple it reads.

## Output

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
```

## Reading

Line 3 has lost the label, which version 2 also carries, because the rollback removes what version 1's portal projects and does not track which traversal supplied a triple.

Line 6 is empty because both versions project the same triples and `traverse` skipped injection on the stored `cga:lastProjectionHash`, which clearing the interior had left in place.

In line 9, version 1's interior changed its flow from 10 to 30 after the traversal. The rollback removed the label and the flow of 30, which the target did not hold, and left the flow of 10.

Lines 3 and 9 are the reason decision 0010's refresh clears the interior instead of rolling back, and line 6 is the reason it also deletes the hash.
