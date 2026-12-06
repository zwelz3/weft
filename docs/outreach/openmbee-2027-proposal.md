# OpenMBEE Workshop 2027 submission proposal

> Proposal for a submission to the OpenMBEE Workshop 2027, not yet submitted. The maintainer submits it; this copy records the plan and the abstract that were reviewed. Repository state is read from the status issue [zwelz3/weft#32](https://github.com/zwelz3/weft/issues/32) and `main` at `2ade64f` on 2026-12-05, with holonic pinned at commit `e2ca387` (decision 0003), sysml-toolkit 0.13.0 at commit `c8d256b` (decision 0002) with the patches `0001` to `0003` in `toolkit/patches/` applied (decision 0011), and specl 1.0.0. The `weft` package derives the normative graph and ships the profile package with its SHACL shapes, merged in [zwelz3/weft#61](https://github.com/zwelz3/weft/pull/61) on 2026-12-05. The projection, the adapters, the version and model holons, the intents, and the MCP service are planned and not built.

## The call as read

The EasyChair call (`https://easychair.org/cfp/openmbee2027`) was read from a saved copy of the page on 2026-12-01. Rows marked "Website" come from the workshop website's source (the public repository `Open-MBEE/openmbee-workshops.github.io` at commit `a3123dc`) and its wiki.

| Item | Value | Source |
|---|---|---|
| Event | OMBEE27, OpenMBEE Workshop 2027, "Leveraging Open Source in Systems Engineering", Caltech, Pasadena, February 3 to 5, 2027 | Call |
| Venues | OpenMBEE sessions at INCOSE IW 2027 (Torrance, January 30 and February 1); in-person workshop at Caltech (February 4 and 5); reception at JPL (February 3, separate registration and visitor clearance by January 7) | Website |
| Abstract registration deadline | December 15, 2026 | Call |
| Submission deadline | January 22, 2027 | Call |
| Submission link | `https://easychair.org/conferences/?conf=ombee27` | Call |
| Contribution types | Technical presentations (new technologies, methods, implementations, integrations, and demonstrations) and industrial case studies | Call |
| What is submitted | A concise abstract describing the contribution, its relevance to open-source systems engineering, and the key outcomes or lessons to be shared | Call |
| Scope | Submissions use or directly relate to open-source technology, preferably from the OpenMBEE and OpenSysML communities; integrations between open-source and commercial technologies are allowed | Call |
| Topics this submission addresses | SysML v2 and KerML implementations and applications; open-source modeling tools, libraries, and infrastructure; AI-assisted systems engineering; model collaboration, version control, and digital engineering | Call |
| Publication | Accepted contributions are presented and made publicly available through the workshop's published materials | Call |
| Slot length | Draft Caltech agenda shows 40-minute "TBA" slots | Wiki, marked draft |
| Not stated | Abstract word limit, review criteria, whether anything beyond the abstract is due on January 22 | Call |

An industrial case study would identify the adopter, and the talk does not name the adopter, so the submission is a technical presentation, a type the call defines to include demonstrations. Accepted contributions are published, so the abstract, the slides, and the demonstration use only the public F Prime stand-in under `data/fprime-comccsds/`, its model in `models/fprime-comccsds/`, and other repository content.

## Framing

| Title | Type | Format |
|---|---|---|
| "How MBSE and RDF technologies combine for spec-driven development and the digital thread" | Technical presentation with a demonstration | A short talk followed by a demonstration, in one slot |

Spec-driven development gives AI coding agents a written specification to work from. specl, an open-source specification language at 1.0.0 by the same maintainer, does this for software with Markdown specifications that are translated to RDF and validated with SHACL. Systems engineering already produces richer specifications (requirements decomposed with a verification method each, interface definitions, allocation of function to components, and the instance data that realizes them). SysML v2 textual notation in git makes those specifications reviewable and checkable like code. Weft, a thought experiment and working space for combining systems engineering practice with agent-assisted development, carries specl's RDF graph contract and SHACL validation to SysML v2, and it keeps the reasons for a modeling choice in decision records rather than in stored prompts (AGENTS.md rule 2). Its package derives the normative graph from the model and ships the profile's SHACL shapes for that graph ([zwelz3/weft#61](https://github.com/zwelz3/weft/pull/61)). The design links the model to the tests, commits, and instance data around it and serves it to agents in two directions through one MCP service ([docs/plans/mcp-service.md](../plans/mcp-service.md)); both directions are planned.

- **Capture.** An agent writes requirements and interfaces as SysML v2. sysml-toolkit's checks and Weft's policy shapes are its repair loop, and a pull request is the review gate.
- **Serve.** A development agent asks the service for what one task needs. The service runs an intent (decision 0010), assembles the answer from the model and the linked sources in an ephemeral holonic working holon, and returns it with its validation report and the provenance of the run.

holonic supplies what separates serving the model from exposing it. An MCP wrapper around the SysML v2 API or a SPARQL endpoint answers the queries an agent sends over the data the endpoint reaches. Weft's design places the model and its sources behind holonic portals and membranes, which gives the planned service three properties an open endpoint lacks:

- **Directed access.** The model holon states the intents an agent may request and reaches the model's versions and the linked sources through icon portals. At tier 0 this directs an agent and does not restrict it (decision 0010); in the demonstration and the measurement, the development agent's only tool is the service.
- **A completeness gate.** The working holon's membrane validation decides whether the agent has what its task needs, and the service returns the validation report without content when it does not.
- **An audit trail.** Each traversal in a run is recorded with PROV-O, and the run's provenance names the agent and the commit the ref resolved to (decision 0010). This plan proposes that the service identify the agent by the name its MCP client reports, which no record yet states, so the identity would be self-reported; authenticating it is a tier 1 question ([docs/plans/intent-enforcement-spike.md](../plans/intent-enforcement-spike.md)).

The thesis the audience can test is that a SysML v2 model linked to its tests and instance data gives an agent scoped, validated, and attributable context that a Markdown specification does not, and that an MCP service lets an MCP-capable agent use it.

## What the demonstration shows Weft contributes

The demonstration runs on three open-source projects besides Weft (sysml-toolkit, holonic, and the MCP protocol and SDK) and on a commercial language model (risk 7), so each claim is attributed to the component that delivers it. A step that shows only sysml-toolkit, holonic, MCP, or the language model at work is not evidence for Weft. Of the Weft parts the table names, the derivation of the normative graph, the policy shapes, and the trace links are built (the last two merged in [zwelz3/weft#61](https://github.com/zwelz3/weft/pull/61)), and the rest are planned; the work items below track each.

| Claim | Evidence | sysml-toolkit | holonic | Weft |
|---|---|---|---|---|
| An agent can write a specification that is checked as it writes | Steps 3 and 4 | Metamodel well-formedness | Membrane validation | Policy shapes (a requirement has a short name, a verification method, and a verification case, at Warning severity; a requirement the thread links to has a short name, at Violation severity); the capture tools |
| The model is linked to tests, commits, and instance data, and the links show gaps | Steps 2 and 5 | Parsing | Source holons, portals | Derivation, projection, trace links, the dictionary and test adapters, the gap query |
| Versions are refs in git, compared without a server | Step 5 | | Version holons | Version holons per ref (decision 0010), git as the record (decision 0001) |
| An agent receives what a task needs, or no content when the collection is incomplete | Steps 6 and 7 | | Working holon, membrane | The intent definition, the model holon, the serve tools |
| Agent-written work traces back to the specification state it was given | Step 8 | | PROV-O records | Recording the agent and the resolved commit (decision 0010) |
| Scoped context improves agent output over a Markdown specification | The measurement | | | The intent's content and the measurement |

## Abstract as submitted

The maintainer submitted this title, abstract, and keywords through EasyChair on 2026-12-05. The text below is the submitted text, copied unedited.

Title: How MBSE and RDF technologies combine for spec-driven development and the digital thread

Abstract (354 words):

> While spec-driven development usually gives AI coding agents a Markdown specification, an MBSE process already produces a richer specification (requirements decomposed with a verification method each, interface definitions, allocation of function to components, and reviews that approve them). SysML v2 gives that specification a standard route into RDF, because OMG's published schema gives each metaclass an IRI and the SysML v2 API defines a JSON-LD serialization. This talk discusses and demonstrates four outcomes an MBSE process and RDF technologies (RDF, SHACL, and PROV-O) give spec-driven development and the digital thread: verification gaps found by a query over the thread, agent-written requirements checked before a person reviews them, task context that an agent receives only when it is complete, and agent work that traces to the model commit it was built from. Weft, an open-source thought experiment built on sysml-toolkit and holonic, derives an RDF graph from SysML v2 textual notation in git, types each element with OMG's metaclass IRI, and validates project policy over the graph with SHACL, carrying the graph contract of specl (a specification language for agent-driven software development) to SysML v2. Its planned design links the graph to the tests, commits, and instance data around the model and serves it to agents through one MCP service, where holonic assembles and validates what each task requests and records the run in PROV-O. The demonstration replays the pull request to NASA's F Prime flight software framework that added requirement SVC-COMQUEUE-013 with its drop-count telemetry and five unit tests. An agent captures the requirement, the thread shows the verification gap it opens, and a development agent given the service's answer proposes tests, which are compared with the ones F Prime's developers wrote. A measurement compares how completely agents recover F Prime's own requirement-to-test links from the service's answer, from F Prime's Markdown design document, and from the source tree, and the talk reports the result whichever source does best. The talk closes with two conditions a team has to meet before it can trust such a thread: links that survive ordinary edits to the model, and validation that shows its shapes reached the graph.

Keywords: SysML v2; model-based systems engineering; digital thread; RDF; SHACL; PROV-O; AI-assisted development; spec-driven development; Model Context Protocol; F Prime

The submitted abstract commits to the full demonstration and to the measurement.

## Talk outline

The 40-minute slot is divided into about 12 minutes of talk, 18 of demonstration, and 10 of questions.

1. Spec-driven development and what it lacks. The practice rests on agents working better from a written specification, and a Markdown specification has only the structure its language gives it. specl is the first step, with stable identifiers, an RDF graph contract, SHACL tiers, and a maturity score.
2. What systems engineering adds. Requirement decomposition with verification methods, interface definitions, allocation, instance data, and traceability, all as SysML v2 text in git (decision 0001 makes git the record and Flexo MMS an optional mirror).
3. The two directions and the MCP service. The tool surface, the review gate, and why prompts are not stored (decision records hold the reasons). sysml-toolkit checks metamodel well-formedness, and SHACL checks project policy (AGENTS.md rule 6).
4. Intents and portals, on one slide. RDF lets a client describe and reference resources and gives no means of collecting by purpose; an intent states what a task needs, and holonic's portals, membranes, and provenance assemble it, gate it, and record it. The slide uses only the terms holon, portal, and validation.
5. Why not F Prime's own code generation. FPP generates component and port code from its own model; requirements, verification, rationale, and traceability are outside it, and the gap between requirements and implementation is where the agents work. In a project that starts from SysML, the model precedes the FPP; the stand-in model was written from the FPP because F Prime publishes no SysML.
6. Lessons. Identifier churn under edits (spike M1), identifiers that depend on the source names given to the toolkit (spike M2), the vacuous SHACL pass that holonic's untargeted-node report exposed, and the graph contract as a data migration surface.

## Demonstration on F Prime pull request 6174

F Prime commit `fa2fe56` (pull request 6174) added SVC-COMQUEUE-013 ("`Svc::ComQueue` shall report cumulative, per-port message drops caused by async ingress and managed queue overflow separately, including both overflow policies and disabled queues"), four drop-count telemetry channels (`comIngressDropped`, `buffIngressDropped`, `comManagedDropped`, `buffManagedDropped`), which the generated dictionary carries, and five unit tests tagged with the requirement (`data/fprime-comccsds/trace/commits.csv` lists the requirement row and the tests). The demonstration replays that change. The stand-in model in `models/fprime-comccsds/` ([zwelz3/weft#57](https://github.com/zwelz3/weft/pull/57)) is committed in two steps, a base ref without SVC-COMQUEUE-013 (`659059a`) and the capture that adds the requirement, its `satisfy` claim, and the four channels on `Svc::ComQueue` (`59fe8e9`), so the live capture recreates a change with a known answer. The known answer is the model after step 4: `59fe8e9` declares the requirement's `test` verification method, the live capture in step 3 leaves it out, and the agent adds it in step 4 when `validate` warns. The live capture in step 3 adds the four channels along with the requirement, as `59fe8e9` does, because the captured ref is paired with the dictionary at `fa2fe56`, which holds them. The stand-in is extracted at F Prime commit `433db6e`, after pull request 6174, so its dictionary already holds the four channels and its test inventory already holds the five tests. The demonstration therefore pairs the base ref with a dictionary and test inventory extracted at `fa2fe56`'s parent, and the captured ref with the dictionary at `fa2fe56` and the test inventory at its parent. That second pairing is constructed (in F Prime the channels and the tests landed in one commit), and the talk says so; it models the state in which a requirement and its telemetry are designed and its tests are not yet written. F Prime's five tests are held out of every input the development agent receives, and appear only in step 8's comparison.

The Weft steps (checks, derivation, gap queries, intent runs, validation) make no network request (AGENTS.md rules 1 and 9). The language model is remote, so the demonstration as a whole needs a network connection. Agent steps run live with a recorded fallback, because a language model's output varies between runs.

| Step | Minutes | What the audience sees | Component shown |
|---|---|---|---|
| 1 | 1 | The requirement text, the four telemetry rows, and the five tests from pull request 6174 | Context |
| 2 | 2 | The thread on the base ref, which shows each ComQueue requirement with its verification method, its satisfying component, its dictionary rows, and the tests that trace to it by tag, of which the base ref has none because F Prime added the tags in `fa2fe56` | Weft derivation, adapters, gap query |
| 3 | 3 | A capture agent, connected to the MCP service, adds the model elements `59fe8e9` adds except the verification method: SVC-COMQUEUE-013 with its `doc` text, `subject queue : ComQueue`, and `@Rationale`, its `satisfy` claim, and the four drop-count channels on `Svc::ComQueue`. The screen shows the findings `check` reports on the agent's text and the agent's corrections. Those findings vary between runs, so the talk presents the findings of the run shown, live or recorded, as that run's (for example, a reference to an element that does not exist) | sysml-toolkit through Weft's capture tools |
| 4 | 1 | `validate`, with its report filtered to the new requirement, reports at Warning severity that it has no verification method and that no verification case verifies it, which sysml-toolkit's checks accept; the agent adds the `test` verification method, and the verification-case warning stays because the stand-in model has no verification case for any requirement; the pull request diff touches only the added elements | Weft policy shapes in a holonic membrane |
| 5 | 1 | The gap query on the captured ref shows SVC-COMQUEUE-013 with the verification method `test` and no traced test, and the comparison with the base ref shows the requirement is new | Weft version holons per ref |
| 6 | 3 | A development agent, whose only tool is the service, calls `list_intents` and the verification-task intent for SVC-COMQUEUE-013. The screen shows the portals the run crossed (the ref's version holon, the dictionary source holon, the test inventory source holon) and the result: the requirement, its satisfying component, the four drop-count channels, and ComQueue's existing tests | Weft intent and serve tools on holonic |
| 7 | 1 | With the dictionary source removed, the same call fails membrane validation, which names the missing telemetry property, and the service returns no content | holonic membrane on Weft's intent shape |
| 8 | 4 | The development agent proposes test cases for SVC-COMQUEUE-013, shown beside the five tests F Prime's developers wrote; the trace is followed back from a proposed test to the provenance record of the run (the agent and the commit it read) and to the requirement at that commit | Weft and holonic provenance |
| 9 | 2 | The measurement slide | The measurement |

Step 8 shows proposed test cases (names and the assertion each makes) rather than compiled tests, because building F Prime's unit tests on stage adds a toolchain the demonstration does not otherwise need. Whether the proposals cover the behaviors of F Prime's five tests (async ingress drops for each buffer type, concurrent drops, and drop accounting under both overflow policies) is judged on the slide, and the measurement carries the quantitative claim.

## Measurement

The measurement is fixed before any run, and its result is reported whatever it shows.

| Item | Value |
|---|---|
| Task | For each ComQueue requirement, list the unit tests that verify it, from the 31 ComQueue unit tests. The test source is `Svc/ComQueue/test/ut/ComQueueTestMain.cpp`, which declares the tests, and `Svc/ComQueue/test/ut/ComQueueTester.cpp`, which holds their bodies, both at F Prime commit `433db6e`, with every `REQUIREMENT(...)` tag and the five `COMMENT(...)` lines in `ComQueueTestMain.cpp` removed |
| Ground truth | 9 links from the commits in `data/fprime-comccsds/trace/commits.csv` that add one requirement row together with tests: SVC-COMQUEUE-011 to 2 tests (`064fe29`, pull request 4559), SVC-COMQUEUE-012 to 2 tests (`f70926c`, pull request 5884), and SVC-COMQUEUE-013 to its 5 tagged tests (`fa2fe56`, pull request 6174) |
| Arm A | The development agent's only tool is the MCP service; it receives the verification-task intent's result for each requirement |
| Arm B | The agent receives F Prime's Markdown design document for ComQueue (`Svc/ComQueue/docs/sdd.md`, which holds the requirements table) and the test source |
| Arm C | The agent receives `data/fprime-comccsds/` and the test source with file search. The tree excludes the `trace/` tables, `README.md`, which states how many tests carry tags, `source/Svc/ComQueue/docs/sdd.md`, which is arm B's input, and `source/Svc/ComQueue/test/`, whose `ComQueueTestMain.cpp` keeps the tags and comments the stripped test source removes; the requirements' text reaches the agent through `requirements.csv` |
| Controls | The same language model, agent runtime, and prompt in every arm, and a stated number of runs per arm. Every arm receives the stripped test source. In arm A the test inventory and the thread are derived from the stripped source, so the intent's result carries no link the tags or the comments would have supplied |
| Metrics | Recall of the 9 links; links proposed for SVC-COMQUEUE-011 to 013 that are not in the ground truth, reviewed by hand and reported as confirmed or unconfirmed; context consumed; tool calls |

The five `COMMENT(...)` lines are the only `COMMENT` lines in the test source. Each sits on one of the five tests tagged SVC-COMQUEUE-013 and states the behavior its test checks, for example "Count managed queue DROP_NEWEST overflows without inflating ingress counters." They are stripped with the tags, so no arm can recover links from them. Test names are kept, because they are F Prime's code, and every arm sees them, so they are part of the signal each arm can use. Names such as `ComPacketAsyncIngressDrop` and `DepthZeroQueue` restate terms of SVC-COMQUEUE-013 and SVC-COMQUEUE-012.

Recall is the primary metric because the ground truth is partial; a test outside it can verify one of the three requirements without having been added in the same commit, so a proposed link outside the ground truth is not scored as an error until it is reviewed. The other ten ComQueue requirements are excluded from scoring because F Prime's history gives none of them a link per requirement. F Prime commit `bba7669` (pull request 1741) added SVC-COMQUEUE-001 to 009 together with the five tests of the original `TestMain.cpp` as one block, and `c3b2e04` (pull request 3546) added SVC-COMQUEUE-010 without adding a test. Neither commit is in `trace/commits.csv`.

## Work the demonstration depends on

Effort is stated by dependency order and risk only. The work forms three chains and two outcome items. The thread chain is the floor every level of the fallback ladder stands on; the capture tools other than `validate` depend on no Weft work but the model; the serve chain holds most of the new code. The model (item 1), the normative-graph derivation in item 2, and the profile's policy shapes in item 7 are done, and the derivation runs on the stand-in once [zwelz3/weft#58](https://github.com/zwelz3/weft/issues/58) adds its configuration.

| Chain | Order | Work item | Tracked by | Risk |
|---|---|---|---|---|
| Thread | 1 | SysML v2 model of ComCcsds and ComQueue with short names and verification methods, committed as a base ref without SVC-COMQUEUE-013 and a second commit adding it | [zwelz3/weft#22](https://github.com/zwelz3/weft/issues/22), closed by [zwelz3/weft#57](https://github.com/zwelz3/weft/pull/57) (`659059a`, `59fe8e9`) | Done; `sysmlv2 check --strict` passes with no finding. The model imports the spike's stand-in profile (`spike/model/profile.sysml`) and not the profile package that [zwelz3/weft#61](https://github.com/zwelz3/weft/pull/61) merged |
| Thread | 2 | Derivation of the normative graph and projection into version holons for two refs, under the spike namespace with draft labels | [zwelz3/weft#36](https://github.com/zwelz3/weft/issues/36) (closed by [zwelz3/weft#56](https://github.com/zwelz3/weft/pull/56)), [zwelz3/weft#58](https://github.com/zwelz3/weft/issues/58) (the stand-in's configuration), [zwelz3/weft#37](https://github.com/zwelz3/weft/issues/37), [zwelz3/weft#39](https://github.com/zwelz3/weft/issues/39) | High; the package derives the normative graph, and the projection and the version holons are not built |
| Thread | 3 | Source holons for the dictionary and for the test inventory (test names, files, and bodies), and a second extraction of both at `fa2fe56`'s parent with the stand-in's `generate.py` | [zwelz3/weft#38](https://github.com/zwelz3/weft/issues/38) | Medium; the F Prime spike loaded this dictionary as a source holon with spike code, the package has no adapter, `generate.py` has run only at `433db6e`, and the test bodies are in `ComQueueTester.cpp`, which `data/fprime-comccsds/source/` does not hold |
| Thread | 4 | The gap query: requirement, verification method, satisfying component, dictionary rows, traced tests, per ref | [zwelz3/weft#41](https://github.com/zwelz3/weft/issues/41), `queries/` | Low once 2 and 3 exist; the spike's gap analysis (`spike/fprime/matrix.py`) has run on the stand-in |
| Capture | 5 | Decision record for the MCP service: tool contract, transport, write scope, packaging | [zwelz3/weft#42](https://github.com/zwelz3/weft/issues/42) | Low |
| Capture | 6 | Capture tools wrapping sysml-toolkit | [zwelz3/weft#42](https://github.com/zwelz3/weft/issues/42) | Medium; whether the toolkit's Python bindings expose the transformation API at the pinned commit is unverified |
| Capture | 7 | Policy shapes and the `validate` tool | [zwelz3/weft#21](https://github.com/zwelz3/weft/issues/21), closed by [zwelz3/weft#61](https://github.com/zwelz3/weft/pull/61) (`src/weft/shapes/weft-profile.ttl`); [zwelz3/weft#43](https://github.com/zwelz3/weft/issues/43) | Medium; the shapes are done, the `validate` tool is not built, and it needs item 2 |
| Serve | 8 | Model holon and the intent run, with portal templates traversed per run (decision 0010) | [zwelz3/weft#39](https://github.com/zwelz3/weft/issues/39), [zwelz3/weft#40](https://github.com/zwelz3/weft/issues/40) | High; new code, and the IRI patterns for the model holon, the version holons, and the templates are not yet in the graph contract |
| Serve | 9 | Verification-task intent: shape, queries, and acceptance tests | [docs/plans/intent-examples.md](../plans/intent-examples.md), [zwelz3/weft#40](https://github.com/zwelz3/weft/issues/40) | Medium once 3 and 8 exist |
| Serve | 10 | Serve tools (`list_intents`, `run_intent`) | [zwelz3/weft#43](https://github.com/zwelz3/weft/issues/43) | Low once 6 and 9 exist |
| Outcome | 11 | The measurement scripts and their runs | This document | Medium; agent output varies, so the number of runs is fixed before the first run |
| Outcome | 12 | Re-run the identity measurements on the pinned toolkit release; release holonic 0.9.0 so the demonstration installs from PyPI | [zwelz3/weft#59](https://github.com/zwelz3/weft/issues/59) (scheme 3; the re-run of spike 1's scheme-2 measurements recorded in docs/VERSIONS.md has no issue), decision 0003 | Low |

## Fallback ladder

| Level | Demonstration steps | Measurement arm A | Work required |
|---|---|---|---|
| Full | 1 to 9 | The intent's result | All items |
| Without serve | 1 to 5, step 8 with the agent given the gap query's output and `describe_element`, and 9 | The gap query's output for each requirement | Items 1 to 7, 11 |
| Floor | 1, 2, and 5 run on refs committed by hand, with capture shown as a recording | None; the measurement is described as planned | Items 1 to 4 |

The floor still shows Weft's own contribution (the derived thread across the model, the dictionary, and the tests, compared across refs). A floor that showed only the capture tools would show sysml-toolkit through an MCP wrapper.

The January 22 submission is the last point to narrow the talk's scope to a level of this ladder.

## Where Kotar fits

Starforge Kotar is a commercial browser-based SysML v2 environment with a graphical and a textual editor. Kotar 1.2.8-1 was released in two container editions ([zwelz3/weft#13](https://github.com/zwelz3/weft/issues/13)): ENTERPRISE, distributed to customers, adds a server-side git proxy to GitLab, and the public STANDARD edition has no remote git operations but opens a workspace linked to a local folder. A draft architecture diagram in Kotar's public support repository shows a source-control component writing to a textual model repository, with a remote Flexo instance marked optional ([docs/plans/adopter-capabilities.md](../plans/adopter-capabilities.md)). In this talk it belongs in one sentence of the capture segment, described as a commercial browser-based SysML v2 editor, as an example of the call's commercial-integration topic, because a graphical edit that reaches git as text passes through the same checks and review gate as an agent's edit. The round trip in [zwelz3/weft#13](https://github.com/zwelz3/weft/issues/13), closed by [zwelz3/weft#69](https://github.com/zwelz3/weft/pull/69) on 2026-12-05 ([docs/reviews/2026-12-04-kotar-round-trip.md](../reviews/2026-12-04-kotar-round-trip.md)), made four graphical edits in the STANDARD edition. Kotar wrote them to a linked folder, an origin-private file system directory standing in for a folder on disk, which the spike's driver copied into the checkout, and git committed them outside Kotar. Each edit rewrote only the edited element and the references to it, every state passed `sysmlv2 check --strict`, and every short name, metadata usage, and comment survived (OQ11). The spike did not test the ENTERPRISE edition's commit to GitLab, which is the adopter's path, so a claim in the talk about Kotar's edits covers only a linked folder whose files git commits. The spike's linked folder was the origin-private stand-in, so the claim also excludes a folder on disk chosen in the browser's directory picker.

## Risks and open questions for the maintainer

1. Deadline before evidence. The abstract registration deadline (December 15, 2026) falls while most work items are open; the model (item 1), the normative-graph derivation in item 2, and the policy shapes in item 7 are done. The registered abstract commits to the full demonstration; the January 22 submission is the last point to narrow it.
2. A null or negative result. Arm A may not outperform arm B. The measurement is reported either way, and the abstract describes a comparison rather than a finding.
3. Agent variability. Live agent steps can fail on stage. Deterministic steps run live, and agent steps have a recorded fallback.
4. How F Prime's traceability is described. Of the 13 ComQueue requirements, only SVC-COMQUEUE-013 has tests tagged with its identifier, and F Prime tags tests selectively. The workshop is held at Caltech with a reception at JPL, so the talk presents this as what a tag-based trace recovers and not as a defect in F Prime.
5. F Prime attribution. F Prime's notice restricts use of the names Caltech and the Jet Propulsion Laboratory to endorse derived products. Slides credit F Prime as Apache-2.0 source data at the recorded commit and state no endorsement.
6. The model duplicates FPP. The stand-in model restates structure FPP already holds. The talk states why (F Prime publishes no SysML) and that the intended order is the reverse.
7. Open-source scope. sysml-toolkit, holonic, specl, Weft, and the MCP protocol and SDK are open source; the language model is not. The talk presents the language model as a commercial technology integrated with open-source tooling, which the call allows.
8. The review gate. An agent writes the model and another reads it. The pull request on the model and the intent's shape are where a person and a check intervene, and the demonstration shows both.
9. Self-reference. Weft, holonic, and specl have one maintainer, so three of the projects the talk presents are the presenter's own. The first slide states it.
10. The identity design. The lessons segment presents the identifier measurements and the fix Weft has designed, a patch series for sysml-toolkit (decision 0011, [docs/plans/toolkit-identity-patch.md](../plans/toolkit-identity-patch.md)) with no identity patch written yet ([zwelz3/weft#45](https://github.com/zwelz3/weft/issues/45)) and not submitted upstream for now. If the toolkit's maintainers attend, the talk is the first they hear of it, so the maintainer decides before the talk whether to share the design with them first.
11. The adopter. The talk names neither the adopter nor its data. It describes the adopter's editor (OQ11) as a commercial browser-based SysML v2 editor, from its public documentation, and does not name the product (maintainer, 2026-12-04, confirmed 2026-12-05).
12. Draft IRIs. The graph contract is a draft, and the domain of Weft's own vocabulary stays open until [zwelz3/weft#15](https://github.com/zwelz3/weft/issues/15) chooses it. Any IRI shown carries a draft label, as docs/SPEC.md R3.2 labels the terms of Weft's vocabulary, because a later change to it is a data migration (AGENTS.md rule 3).
13. holonic in the demonstration. holonic `main` at `48e4778`, which Weft pins since 2026-12-05 (decision 0003), carries the fixes for holonic #58 and #60, so decision 0010 needs no workaround in Weft. At that commit `traverse_template` also refuses a template that is sealed or marked `cga:isTraversable false`. Decision 0010, as [zwelz3/weft#77](https://github.com/zwelz3/weft/pull/77) revises it, keeps a closed input's template offered and suspends it with `cga:isTraversable false`, so a run of the intent gets a denial report rather than a validation failure. holonic 0.9.0 is not released, so until it is, the audience installs holonic from that commit.

## Framings not chosen

- Measurements of SysML v2 identity and validation. Rests on reproducible results, but reads as a report on sysml-toolkit and does not present what Weft is for. Its results move into the lessons segment.
- Git as the record with Flexo as an optional mirror. This framing was set aside while OQ14 was open, because an open question fits an Open Space or Fishbowl discussion better than a presentation. Decision 0015 has since settled OQ14.
- Intents on their own. Intents are the serve direction of the chosen framing.
