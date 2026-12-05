# Example intents for model-based systems engineering

Decision 0010 makes an intent a SHACL shape graph of what a consumer must hold to carry out one process, with one CONSTRUCT query per input. An intent is checkable only against a process someone carries out, so Weft ships example intents for processes in model-based systems engineering, and each one is a requirement on the derivation, the projection, and the adapters (AGENTS.md rule 8). This brief states the first set and what each one exercises.

## Candidate intents

| Intent | What the consumer must hold | Inputs | Tier |
|---|---|---|---|
| Verification status of a requirement | The requirement, its `satisfy` claims, the verification cases that verify it, and the latest result of each case's test with the commit it ran at | Version holon; CI test results | 0 |
| Verification task for a requirement | The requirement, its verification method, the component that satisfies it, the dictionary rows that component defines, and the component's existing tests | Version holon; dictionary; test inventory | 0 |
| Interface change impact | An interface definition, the parts its usages connect, the requirements that constrain those parts, and the decision records linked to any of them | Version holon; decision records in the checkout | 0 |
| Baseline review readiness | Every requirement at a tag, its check and lint findings, and the tickets that track it with their state | Version holon of the tag; toolkit findings; issue tracker | 1 |
| Rationale of an element | An element, the decision records linked to it, and the commits that changed its text | Version holon; git history | 0 |

The first two intents, chosen on 2026-12-02 and kept until a better first case is found, are verification status of a requirement and the verification task for a requirement, on the public stand-in data under `data/fprime-comccsds/`. SVC-COMQUEUE-013 is the one requirement there with unit tests tagged by its identifier (5 of the 31 in `trace/tests.csv`), so it is the requirement both first runs target. The stand-in holds no SysML model, which [zwelz3/weft#22](https://github.com/zwelz3/weft/issues/22) writes, and no test results, so the verification status fixture adds a test report for those 5 tests. Every input of either intent is in the checkout, so both run at tier 0. Verification status exercises `proj:verifiedBy`, which spike 1's `spike/projection/construct-verified-by.rq` produces, and the trace link from a verification case to a test. No query in spike 1 types a node `proj:VerificationCase`, so the projected graph holds no such triple ([docs/graph-contract.md](../graph-contract.md), Projection vocabulary). The typing is a change to the graph contract (AGENTS.md rule 3), and the projection emits it only after the contract is revised to include it (maintainer, 2026-12-05). The CI test results input records each test's latest outcome and the commit it ran at (maintainer, 2026-12-05). The derivation takes each satisfy claim's verdict from sysml-toolkit's `verify` result, and a verdict that matches no claim or several attaches to none and is reported, as spike 1's parser does (R3.1; maintainer, 2026-12-05).

The verification task for a requirement serves an agent that writes the tests for a requirement with none traced to it, so it needs no test results. The OpenMBEE Workshop 2027 proposal ([docs/outreach/openmbee-2027-proposal.md](../outreach/openmbee-2027-proposal.md)) demonstrates it on SVC-COMQUEUE-013, whose satisfying component defines four drop-count telemetry channels in the dictionary. It exercises the dictionary and test inventory adapters, which verification status does not. The two intents share the version holon and the query for a requirement's `satisfy` claims and differ in one input each (test results, the dictionary), so building both tests that an intent reuses another intent's queries rather than restating them.

## Deliverables

| Path | Content |
|---|---|
| `intents/verification-status/shape.ttl` | The intent shape, with the severity of each property |
| `intents/verification-status/*.rq` | One CONSTRUCT query per input |
| `intents/verification-status/fixture/` | Inputs on which the intent conforms, and one input set per missing kind of data on which it does not |
| Tests | The acceptance criteria below |

The paths are proposals, shown for verification status; the first two intents fix them, each in its own directory, and later intents follow them.

## Acceptance criteria

1. A run on the complete fixture conforms.
2. A run with any one input removed reports a Violation that names the missing property.
3. Every property the shape requires at Violation severity is produced by one of the intent's queries (decision 0010).
4. A test asserts that every intent Weft ships is run against a model in this repository.

## Inputs

- Decision 0010 and OQ17 for the intent's structure; OQ6 for the derived shapes an intent may reuse.
- The projection vocabulary in [docs/graph-contract.md](../graph-contract.md), whose namespace waits on [zwelz3/weft#15](https://github.com/zwelz3/weft/issues/15) and [zwelz3/weft#18](https://github.com/zwelz3/weft/issues/18). The first intent is written against the spike's `proj:` terms and moves with them.
- The profile's trace metadata ([zwelz3/weft#21](https://github.com/zwelz3/weft/issues/21)) for the link from a verification case to a test.
