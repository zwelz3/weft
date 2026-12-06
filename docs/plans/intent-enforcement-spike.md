# Research spike on enforcing intents at tier 1

At tier 0 an intent directs a consumer and does not control it (decision 0010); a reader of the checkout can open any source directly. Enforcement means that a consumer obtains a source's data only through a portal its intent names, and only the part the intent's query selects. That requires a service between the consumer and the source, which makes it a tier 1 addition under decision 0001. This brief states the questions the spike answers before any decision on enforcement is drafted.

## Questions

1. Which component enforces. Candidates are the holonic Fuseki backend with a dataset or graph view per run, the access control of Flexo MMS, an OSLC service in front of each source, an ODRL policy engine evaluating `odrl:purpose` constraints, and a data space connector implementing the Dataspace Protocol.
2. What identifies the intent to the enforcing component. Candidates are the agent IRI holonic records on each traversal, an OAuth scope per intent, and an ODRL purpose.
3. What enforcement means for a source held in git. Git grants read access per repository, so a source in the same repository as the model is readable whole by anyone who can read the model.
4. Whether the enforcing component can run the intent's CONSTRUCT queries itself, so that only the selected data leaves the source, or only gates access to a whole source holon.
5. How a refused traversal is recorded, so that a working holon that fails its membrane because of a refusal is distinguishable from one that fails because data is missing.

## Deliverables

A report under `spike/` that answers each question with what was run and on which versions, and a proposed decision record if one candidate meets the requirement above.

## Entry conditions

- The first example intent in [docs/plans/intent-examples.md](intent-examples.md) runs at tier 0, so the spike enforces an intent that already works unenforced.
- Whether Flexo is the shared integration layer, which decides whether candidate 1 or candidate 2 is the natural home for enforcement. Decision [0015](../decisions/0015-flexo-mirror-extension.md) settled it on 2026-12-06 ([zwelz3/weft#16](https://github.com/zwelz3/weft/issues/16)). Git is the only integration point, and Flexo is an optional mirror built as an extension outside Weft's package. The access control of Flexo MMS therefore reaches only the teams that run that extension, and the holonic backend is the candidate that reaches every installation.
