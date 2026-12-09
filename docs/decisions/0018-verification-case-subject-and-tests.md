# 0018. A verification case links its subject and its tests

- Status: proposed (for R7.3 of [docs/SPEC.md](../SPEC.md), from the maintainer's decision of 2026-12-08 that a component's existing tests are reached through the model); the numbered choices under Decisions for the maintainer await confirmation, except choice 5, which the maintainer decided on 2026-12-09
- Date: 2026-12-08
- Amends: [0013](0013-trace-metadata.md), for the property a `validatedBy` key of a verification case is emitted as, and [0016](0016-report-projection-graph.md), by one report term and by the purpose of the report graph

## Context

R7.3's verification task intent holds a requirement, its verification method, its satisfying component, the dictionary rows that component defines, and the component's existing tests ([docs/plans/intent-examples.md](../plans/intent-examples.md); step 6 of the demonstration in [docs/outreach/openmbee-2027-proposal.md](../outreach/openmbee-2027-proposal.md) shows "ComQueue's existing tests"). Before this record, the model held no element that relates `ComCcsds::comQueue` to a test. The only relation was the file layout of F Prime's repository, `Svc/ComQueue/test/ut/`, which no adapter reads.

The maintainer decided on 2026-12-08 that, in SysML v2, a component's tests are the verification cases whose subject is that component, with the tests traced from those cases. The F Prime stand-in model therefore gains a verification case whose subject is `ComCcsds::comQueue`, whose `WeftProfile::TraceLinks` metadata carries one `test:` key for each ComQueue unit test at the parent of F Prime commit `fa2fe56`, and whose objective verifies no requirement. On 2026-12-09 the maintainer decided that on `main` the case names the 31 tests of the inventory `main` pairs instead (choice 5). F Prime has no such element. Weft adds it to express the component's existing tests, and it restates no FPP.

Decision 0013 emits each trace feature under one property, whatever element the metadata annotates. A `validatedBy` key on a verification case would therefore be emitted as `oslc_rm:validatedBy`. OSLC Requirements Management defines `oslc_rm:validatedBy` as a property of its Requirement resource, whose value is a resource, such as a test case, that validates the requirement. A verification case is not a requirement. A triple `<case> oslc_rm:validatedBy <test>` states that the case is a requirement the test validates, and a consumer that reads `oslc_rm:validatedBy` as a link from a requirement to a test counts the case's tests as a requirement's.

OSLC Quality Management defines a Test Case resource, the criteria that determine whether a system behaves correctly under a set of circumstances, and a Test Script resource, a program or list of steps used to conduct a test. A test case links to the test scripts it uses with `oslc_qm:usesTestScript` (`http://open-services.net/ns/qm#usesTestScript`). A SysML verification case states the subject, the objective, and the verdict of a check. That is the role of an OSLC QM test case. A GoogleTest test, such as F Prime's `Nominal.Send`, is a program that conducts a test. That is the role of a test script.

Decision 0016 places in the report graph the terms that the traceability matrix and the gap analysis read. The projection had no term for a verification case's subject. `proj:VerificationCase` types only a case whose objective verifies a requirement with a declared short name (graph contract 0.5.0), and the report graph's `proj:verifies` links only a case that verifies a requirement.

sysml-toolkit at the commit decision 0002 pins, with the patch series of `toolkit/patches/`, exports `subject queue : ComQueue = ComCcsds::comQueue;` in a verification case usage as a `ReferenceUsage`, the case's `subjectParameter`, that owns a `FeatureValue` whose `value` is a `FeatureReferenceExpression` whose `referent` is the part usage `ComCcsds::comQueue`. The subject also owns an implied `Subsetting` and an implied `Redefinition` of standard library features. A requirement or case usage with no subject of its own has the usage itself as its `subjectParameter` in the exported JSON, where the toolkit's own contract gives the subject it inherits from its definition. [zwelz3/weft#135](https://github.com/zwelz3/weft/issues/135) records the defect for a patch under decision 0011. A usage such as `verification v : VDef = other;` therefore owns the `FeatureValue` of `= other` and is also its own subject parameter. The stand-in pump model in `src/weft/test/data/pump-system/` binds its verification case's subject in the same form (`subject testSystem : PumpSystem = pumpSystemUnderTest;`).

## Decision

### The property of a test key on a verification case

A `validatedBy` key of `TraceLinks` metadata that annotates a `VerificationCaseUsage` or a `VerificationCaseDefinition` is emitted as `oslc_qm:usesTestScript`, from the case to the key's IRI. On every other element, a `validatedBy` key is emitted as `oslc_rm:validatedBy`, as decision 0013 states. The range was decided first (AGENTS.md rule 5): the value is the IRI of a test, the record the test inventory and test result adapters mint under the `test` key kind's base, so the property is an object property and is never emitted with a literal.

This decision covers verification cases only. A case is the element that the maintainer's decision of 2026-12-08 relates to a component's tests, and OSLC QM defines the role of a test case. A `validatedBy` key on a part, an action, a port, or any other element that is not a requirement is still emitted as `oslc_rm:validatedBy`. Such a key states the same thing about that element that the case's key stated before this decision. Which property such keys take stays open, and no model in this repository holds one.

Authoring does not change. A verification case carries its tests in the same `validatedBy` feature a requirement does, and the derivation chooses the property from the annotated element's metaclass. One metadata usage that annotates a requirement and a verification case gives the requirement `oslc_rm:validatedBy` and the case `oslc_qm:usesTestScript` for the same key. One test IRI can be the object of both properties. It is the object of `oslc_rm:validatedBy` from a requirement, a role OSLC RM describes as a test case, and of `oslc_qm:usesTestScript` from a verification case, whose range OSLC QM declares as a test script. No triple types the case `oslc_qm:TestCase` or the test `oslc_qm:TestScript`, because [zwelz3/weft#97](https://github.com/zwelz3/weft/issues/97) keeps alignment out of the instance data, so the two roles contradict nothing in the graph. Whether a test record is a test script, a test case, or neither is left to #97.

`weft.profile.trace_property` makes the choice, and `weft.profile.LINK_PROPERTIES` lists every property the trace metadata is emitted as.

### The case's subject in the report graph

The report graph (decision 0016) gains one term.

| Term | Kind | Domain | Range | Query |
|---|---|---|---|---|
| `proj:caseSubject` | Object property | None declared | None declared | `case-subjects.rq` |

`proj:caseSubject` links a verification case usage or definition to the `referent` of the `FeatureReferenceExpression` that is the value of a `FeatureValue` of its subject parameter, when the case owns that parameter. The feature value can be a binding (`subject tested : Pump = pump;`), an initial value (`:= pump`), or a default (`default pump`), and each gives `proj:caseSubject`, because each names the feature that the case states as its subject. A case usage that redefines a definition's default subject gets its own triple from its own value. A subject given only a type, a subject that subsets or references a feature (`subject tested :> pump;`), a case usage that takes its subject from its definition, and a case that is not a verification case give no `proj:caseSubject`. The case must own its subject parameter. A subject parameter that a case usage inherits from its definition belongs to the definition, and the definition gets the triple. The toolkit exports a usage without a subject of its own as its own subject parameter (#135). The case does not own itself, so such a usage gives none either, and a usage valued by another feature (`verification v : VDef = other;`) is not read as having `other` for its subject. The rule holds before and after the toolkit patch #135 calls for. The domain is not declared because a verification case can be a usage or a definition, and the range is not declared because SysML lets a subject be any feature.

The report graph restates each `oslc_qm:usesTestScript` triple of the normative graph, as it restates the other trace links (`trace-links.rq`).

The traceability matrix and the gap analysis read neither `proj:caseSubject` nor `oslc_qm:usesTestScript`. The verification task intent (R7.3) reads them. This decision therefore widens the purpose of decision 0016's report graph from the terms the matrix and the gap analysis read to the terms that a report or an intent reads over the projection.

### Reading a component's tests

A component's existing tests are the values of `oslc_qm:usesTestScript` on the verification cases whose `proj:caseSubject` is the component:

```sparql
SELECT ?case ?test WHERE {
  ?case proj:caseSubject ?component ;
      oslc_qm:usesTestScript ?test .
}
```

A test a verification case uses is not a test that traces to a requirement. The gap analysis's `untested` kind (R8.2) reads `oslc_rm:validatedBy` on the requirement and the paired test inventory's tags, and a test reached through a verification case, including one whose objective verifies the requirement, does not close it.

### The F Prime stand-in

`models/fprime-comccsds/comqueue-verification.sysml` holds the package `ComQueueVerification` with the verification case usage `comQueueUnitTests`. Its subject is `queue : ComQueue = ComCcsds::comQueue`. Its `TraceLinks` metadata holds as `test:` keys the test identifiers of the test inventory each ref pairs (choice 5): on `main`, the 31 of `data/fprime-comccsds/trace/tests.csv`, and at the two tags, the 26 of `data/fprime-comccsds/at/fbdc473/trace/tests.csv`. Its objective holds documentation text and no `verify`. It has no declared short name. The file's comment and the case's documentation state that Weft added the case and that it restates no FPP. Both demonstration tags, `fprime-base` and `fprime-capture`, hold the file, so the pair still differs only by SVC-COMQUEUE-013 and its four drop-count channels.

## Decisions for the maintainer

Each item is the default this record takes, except choice 5, which states the maintainer's decision of 2026-12-09.

1. The property of a test key on a verification case. Default: `oslc_qm:usesTestScript`, chosen by the annotated element's metaclass. The choice decides verification cases only. A key on any other element that is not a requirement is still emitted as `oslc_rm:validatedBy`, and the property for those elements stays open. Alternatives: `oslc_rm:validatedBy` as decision 0013 states, which needs no amendment and leaves a consumer of OSLC RM to count a case as a requirement; or a new `TraceLinks` feature for a case's tests, which changes the profile in every project and leaves `validatedBy` on a case emitted as `oslc_rm:validatedBy`.
2. The subject term. Default: `proj:caseSubject`, in the report graph, for verification cases only, which widens the report graph to the terms an intent reads. Alternatives: `proj:subject` for requirements and cases, which widens the term later only through a migration; or the projection graph `{holon IRI}/projection`, which decision 0016 keeps for the terms of contract 0.7.0.
3. The subject forms. Default: a subject parameter the case owns, whose feature value, bound, initial, or default, is a feature reference. Alternatives: also a subject that subsets or reference-subsets a feature, excluding the implied subsettings of standard library features; or also a case usage that takes its subject from its definition.
4. The case in the stand-in model. Default: a verification case usage without a declared short name, in a package and file of its own, so no existing element's identifier changes. Alternatives: a short name, which would read as an F Prime identifier in the model's naming; or a verification case definition whose subject is typed `Svc::ComQueue`, which gives no `proj:caseSubject` under choice 3.
5. The tests the case names. Decided by the maintainer on 2026-12-09: option (a). On each ref, the case names the tests of the test inventory that ref pairs. `fprime-base` and `fprime-capture` pair the 26 tests at `fa2fe56`'s parent, and `main` pairs the 31 at `433db6e`. On `main` the case names those 31 tests: the 26, followed by the five that the inventory at `433db6e` adds. The tag commits already named their 26, so the demonstration pair was not re-made, and the pair still differs only by SVC-COMQUEUE-013 and its four drop-count channels. `test_each_fprime_ref_holds_the_verification_case_of_comqueues_existing_tests` in `src/weft/test/test_holons.py` asserts three things: each ref's case names exactly the tests of its paired inventory table, each of those tests is a record of the ref's test inventory holon, and `main` names 31 and each tag 26. No gap count changes, because a test the case names closes no gap (choice 6).

   The ref that arm A of [zwelz3/weft#127](https://github.com/zwelz3/weft/issues/127) runs on is one of #127's measurement parameters, and this decision does not set it. As configured, `main` cannot serve arm A:
   - `models/fprime-comccsds/weft.toml` pairs no dictionary source with `main`. On a trial merge with #128, the verification task for SVC-COMQUEUE-013 on `main` does not conform, with the finding "The satisfying component defines no dictionary entry.", and returns no content. On `fprime-capture` the same task conforms.
   - `main` pairs `test-inventory-433db6e`, whose rows tag the five ground-truth tests of SVC-COMQUEUE-013 with that requirement, and `main`'s report traces exactly those five tests to it. With a dictionary added, arm A on `main` would receive those five links directly.

   Running arm A on `main` would therefore also require pairing `main` with the dictionary at `fa2fe56` and with a test inventory derived from the stripped test source, as the proposal's Controls row requires for arm A. That changes `main`'s source pairing, its report graph, and the graph contract's figures for `main`. On a tag, the case names 26 tests while the stripped source declares 31, and the five tests left over are SVC-COMQUEUE-013's ground truth (Consequences). On a tag, #127 would therefore withhold the case's list from arm A or record the asymmetry.

   The options not taken were:
   - (b) The case keeps 26 on every ref, and #127's parameter record withholds the case's test list from arm A. On `main` the verification task would omit five tests that exist at `433db6e`.
   - (c) The case keeps 26 on every ref, and #127 records the partition as a known asymmetry of arm A. Arm A's result for SVC-COMQUEUE-013 would not be comparable with arms B and C.
6. The `untested` kind. Default: unchanged; a test reached through a verification case does not close it. Alternative: count a test that a case verifying the requirement uses, which changes R8.2's text.
7. The profile corpus. Default: `VER-003` in `models/profile-corpus/requirements.sysml` gains a `validatedBy` key, so the corpus that exercises every trace property exercises `oslc_qm:usesTestScript` (AGENTS.md rule 8). Alternative: the F Prime model alone exercises it.

## Consequences

The graph contract's increment is additive for every model in this repository: no IRI changes, and no existing triple is removed. The F Prime model's normative graph gains 244 elements on `main` and 214 at each tag, all in the new file. The stand-in pump model's report graph gains one `proj:caseSubject` triple, from `pumpSystemAcceptanceTest` to `pumpSystemUnderTest`. A user model that had a `validatedBy` key on a verification case loses its `oslc_rm:validatedBy` triple and gains an `oslc_qm:usesTestScript` triple, which is a migration (AGENTS.md rule 3).

The demonstration's gap stays. The case verifies no requirement, so all 20 requirements of the F Prime model remain without a verification case, and the case's tests close no `untested` gap. SVC-COMQUEUE-013 still opens its `unverified`, `untested`, and `untracked` gaps between `fprime-base` and `fprime-capture`.

The case alone does not settle whether the measurement in the proposal is fair; the ref arm A runs on does (choice 5). The case states no link from a requirement to a test. Among its tests it names two ground-truth tests of SVC-COMQUEUE-011 and two of SVC-COMQUEUE-012, only as ComQueue's tests. The proposal's Controls row gives every arm the stripped test source, which declares the 31 tests at `433db6e`. At the tags the case names the 26 tests at `fa2fe56`'s parent, and the 31 minus those 26 are exactly the five ground-truth tests of SVC-COMQUEUE-013: `OffNominal.BufferAsyncIngressDrop`, `ComPacketAsyncIngressDrop`, `ConcurrentComAsyncIngressDrop`, `FifoDropNewestAccounting`, and `FifoDropOldestAccounting`. That partition would answer 5 of the 9 links for an arm A run on a tag with full precision, and arms B and C receive no such partition. On `main` the case names all 31 tests, so the case gives no partition there. As configured, however, `main` pairs no dictionary and pairs an inventory that tags those five tests (choice 5).

The intent runner can read the satisfying component's tests through `proj:caseSubject` and `oslc_qm:usesTestScript` in the report graph, and the test inventory's records of those tests share their IRIs, because the keys and the inventory's rows use one identifier.

## Alternatives considered

- `oslc_rm:validatedBy` on the case. Rejected because OSLC RM defines the property on a requirement (Context), and the case would read as a requirement validated by its tests.
- A Weft draft property, such as `wp:usesTest`. Rejected because OSLC QM defines one, and decision 0013 uses an OSLC property wherever OSLC defines one.
- The case typed `proj:VerificationCase` in the projection graph. Rejected because it changes the extension of an existing term of contract 0.5.0 (AGENTS.md rule 3).
- The subject read from the case's type or from any subsetted feature. Rejected because every subject subsets a standard library feature, and a type names a definition, not the component instance a `satisfy` claim names.
