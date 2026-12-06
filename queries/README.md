# Thread queries

The five SPARQL queries in this directory are the specification for spike 1, step 4 ([zwelz3/weft#2](https://github.com/zwelz3/weft/issues/2)), and for the projection. They are taken from the requirements traceability matrix and the gap analysis in [docs/plans/adopter-capabilities.md](../docs/plans/adopter-capabilities.md), so the spike measures the projection against the queries the adopter runs.

| File | Report | Question |
|---|---|---|
| [requirement-satisfied-by.rq](requirement-satisfied-by.rq) | Traceability matrix | Which elements satisfy each requirement, with the `verify` verdict for each claim |
| [requirement-verified-by.rq](requirement-verified-by.rq) | Traceability matrix | Which verification cases verify each requirement |
| [unsatisfied-requirements.rq](unsatisfied-requirements.rq) | Gap analysis | Which requirements have no satisfying element |
| [unverified-requirements.rq](unverified-requirements.rq) | Gap analysis | Which requirements have no verification case |
| [orphan-components.rq](orphan-components.rq) | Gap analysis | Which components no requirement concerns |

Each file states, in its header comment, the question it answers, the projection terms it uses, and its expected columns. The terms are the ones [docs/graph-contract.md](../docs/graph-contract.md) fixes under Projection vocabulary, in the draft namespace `https://example.org/weft/projection-vocab#` that `weft.vocabulary.PROJECTION` defines (R3.2).

`src/weft/test/test_projection.py` runs each query against the projection of the stand-in pump model, the F Prime ComCcsds model, and the profile corpus. It compares the columns with the ones the query's header states, the rows on the pump model and the corpus with the ones it records, and the row counts on the F Prime model with the ones it records. The same file fails when a query states a namespace for Weft's own terms that differs from `weft.vocabulary`.
