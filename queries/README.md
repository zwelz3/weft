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

## Reports

The `weft` package ships the queries its reports run in `src/weft/queries/`, so they resolve from the installed package (AGENTS.md rule 9). The five queries above are among them with the same text, and `src/weft/test/test_report.py` compares the two copies. `weft.report` runs the package's queries with rdflib over the union of three kinds of graph: a ref's normative graph, its projection, and the interior of each source holon that the model holon pairs with the ref by `mdl:resolvedAgainst`. No query names a graph. A report reads graphs and emits no triple, so it is not part of the [graph contract](../docs/graph-contract.md).

The projection carries no verification method, owner, derivation, or trace link, so the queries for those columns read the normative graph. The standard library's elements have no subjects in the normative graph. The queries therefore name `VerificationCases::VerificationMethod`, the four `VerificationMethodKind` literals, and `RequirementDerivation`'s three metadata definitions by the identifiers the standard library gives them, as `src/weft/shapes/weft-profile.ttl` does.

### Traceability matrix

`weft.report.matrix` returns one row per requirement, a `proj:Requirement` with a `proj:shortName`, ordered by short name (R8.1).

| Column | Values | Query |
|---|---|---|
| Name | The requirement's declared name | `requirements.rq` |
| Method | `inspect`, `analyze`, `demo`, or `test`, from the `VerificationMethod` metadata on the requirement or on its definition | `requirement-verification-methods.rq` |
| Parent | The requirement that owns it | `requirement-parents.rq` |
| Derived | The requirements at a `#derive` end of a derivation connection whose `#original` end is the requirement | `derived-requirements.rq` |
| Satisfied by (verdict) | Each satisfying element of a `proj:SatisfyClaim` on it, with the claim's `proj:verdict` | `requirement-satisfied-by.rq` |
| Verification cases | Each `proj:verifiedBy` case | `requirement-verified-by.rq` |
| Issues | Each `oslc_rm:trackedBy` target | `requirement-links.rq` |
| Commits | Each `oslc_rm:implementedBy` target | `requirement-links.rq` |
| Tests | Each `oslc_rm:validatedBy` target (basis `validatedBy`), and each test that a paired test inventory tags with the requirement by `tst:taggedWith` (basis `tag`) | `requirement-links.rq` |
| Dictionary rows | Each entry of a paired dictionary that a satisfying element defines by `dict:definedBy` | `requirement-dictionary-entries.rq` |

A tagged test is reported in the Tests column and not as verification (maintainer, 2026-12-04).

### Gap analysis

`weft.report.gaps` returns the entries of six of the seven kinds R8.2 names.

| Kind | Entries | Query |
|---|---|---|
| `unsatisfied` | Requirements that no `proj:SatisfyClaim` names | `unsatisfied-requirements.rq` |
| `unverified` | Requirements with no `proj:verifiedBy` case | `unverified-requirements.rq` |
| `untracked` | Requirements with no `oslc_rm:trackedBy` link | `requirements-without-issue.rq` |
| `unconcerned-component` | Components that no `proj:SatisfyClaim` names as satisfying element | `orphan-components.rq` |
| `derived-without-original` | Requirements at a `#derive` end of a derivation connection that has no `#original` end | `derived-requirements-without-original.rq` |
| `violated-claim` | Satisfy claims whose `proj:verdict` is `violated`, with the requirement and the satisfying element | `violated-claims.rq` |

The seventh kind, issue keys in the model that resolve to no synchronized issue, is not computed, because no source holon holds synchronized issues until the issue adapter exists (R5.4). The rendered gap analysis says so. The model in `src/weft/test/data/gaps/` has exactly one gap of each computed kind.

### Comparison of two refs

`weft.report.compare` returns the requirements only the second ref has, the requirements only the first ref has, each requirement whose rendered columns differ with the values each column gains and loses, the gaps only the second ref has, and the gaps only the first ref has.

### The command

`weft report REF` derives every ref the configuration records from a git checkout, builds the holons with the source holons its options name, and writes the matrix and the gap analysis of `REF` as Markdown, or as JSON with `--json`. `--compare BASE` adds the comparison of `BASE` with `REF`. `--dictionary NAME=PATH@REF` and `--test-inventory NAME=PATH@REF` each add a source holon named `NAME`, read from `PATH` and resolved against the recorded ref `REF`. `weft report --help` lists the other options. The command makes no network request (AGENTS.md rules 1 and 9).

The F Prime demonstration pairs the base ref with the dictionary and the test inventory at `fa2fe56`'s parent, and the captured ref with the dictionary at `fa2fe56` and the test inventory at its parent ([docs/outreach/openmbee-2027-proposal.md](../docs/outreach/openmbee-2027-proposal.md)). In a checkout where the tags `fprime-base` and `fprime-capture` point at the commits `models/fprime-comccsds/weft.toml` records, this command writes the report of the captured ref and its comparison with the base ref:

```console
weft report fprime-capture --compare fprime-base \
  --configuration models/fprime-comccsds/weft.toml \
  --sources 'models/fprime-comccsds/*.sysml' --sources spike/model/profile.sysml \
  --dictionary dictionary-fbdc473=data/fprime-comccsds/at/fbdc473/instance/comccsds-dictionary.csv@fprime-base \
  --test-inventory test-inventory-fbdc473=data/fprime-comccsds/at/fbdc473/trace/tests.csv@fprime-base \
  --dictionary dictionary-fa2fe56=data/fprime-comccsds/at/fa2fe56/instance/comccsds-dictionary.csv@fprime-capture \
  --test-inventory test-inventory-fbdc473-fprime-capture=data/fprime-comccsds/at/fbdc473/trace/tests.csv@fprime-capture
```

SVC-COMQUEUE-013's row on the captured ref has the method `test`, the satisfying component `ComCcsds.comQueue`, the four drop-count channels among its dictionary rows, and no test. The comparison lists SVC-COMQUEUE-013 as new, its `unverified` and `untracked` entries as new gaps, and the four drop-count channels as dictionary rows that each of the other ComQueue requirements gains. With the test inventory at `433db6e` paired with `main` (`--test-inventory test-inventory-433db6e=data/fprime-comccsds/trace/tests.csv@main`), the report of `main` lists the five tests tagged with SVC-COMQUEUE-013 in that row.
