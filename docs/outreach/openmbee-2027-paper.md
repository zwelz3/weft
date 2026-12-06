# How MBSE and RDF technologies combine for spec-driven development and the digital thread

**Author.** [AUTHOR: the maintainer's name, affiliation, and contact address]

**Keywords.** SysML v2; model-based systems engineering; digital thread; RDF; SHACL; PROV-O; AI-assisted development; spec-driven development; Model Context Protocol; F Prime

**Status.** Draft of the technical paper on Weft [1] that accompanies the abstract submitted to the OpenMBEE Workshop 2027 (OMBEE27) on 2026-12-05 [2]. Results already obtained are reported with the repository file that holds them. A result that waits on planned work is a placeholder that names its work item, and the parts of the paper that describe planned work are a plan until that work ships (AGENTS.md rule 10 [1]).

**Repository state.** Weft `main` at `10f44b6`, read on 2026-12-06 [1]. sysml-toolkit 0.13.0 at commit `c8d256b` [3, 4], built with patches `0001` to `0003` [5, 6]. holonic pinned at commit `48e4778` [7, 8]. specl 1.0.0 [9].

**Talk plan.** The submitted abstract and the plan of the talk on `main` [10].

## Talk abstract

The abstract submitted to the workshop, unedited.

> While spec-driven development usually gives AI coding agents a Markdown specification, an MBSE process already produces a richer specification (requirements decomposed with a verification method each, interface definitions, allocation of function to components, and reviews that approve them). SysML v2 gives that specification a standard route into RDF, because OMG's published schema gives each metaclass an IRI and the SysML v2 API defines a JSON-LD serialization. This talk discusses and demonstrates four outcomes an MBSE process and RDF technologies (RDF, SHACL, and PROV-O) give spec-driven development and the digital thread: verification gaps found by a query over the thread, agent-written requirements checked before a person reviews them, task context that an agent receives only when it is complete, and agent work that traces to the model commit it was built from. Weft, an open-source thought experiment built on sysml-toolkit and holonic, derives an RDF graph from SysML v2 textual notation in git, types each element with OMG's metaclass IRI, and validates project policy over the graph with SHACL, carrying the graph contract of specl (a specification language for agent-driven software development) to SysML v2. Its planned design links the graph to the tests, commits, and instance data around the model and serves it to agents through one MCP service, where holonic assembles and validates what each task requests and records the run in PROV-O. The demonstration replays the pull request to NASA's F Prime flight software framework that added requirement SVC-COMQUEUE-013 with its drop-count telemetry and five unit tests. An agent captures the requirement, the thread shows the verification gap it opens, and a development agent given the service's answer proposes tests, which are compared with the ones F Prime's developers wrote. A measurement compares how completely agents recover F Prime's own requirement-to-test links from the service's answer, from F Prime's Markdown design document, and from the source tree, and the talk reports the result whichever source does best. The talk closes with two conditions a team has to meet before it can trust such a thread: links that survive ordinary edits to the model, and validation that shows its shapes reached the graph.

## Abstract

Spec-driven development gives AI coding agents a written specification, and an MBSE process already produces a richer one (requirements with a verification method each, interface definitions, allocation of function to components, and reviews that approve them). This paper examines four outcomes that an MBSE process and RDF technologies (RDF, SHACL, and PROV-O) give spec-driven development and the digital thread (verification gaps found by a query over the thread, agent-written requirements checked before a person reviews them, task context that an agent receives only when it is complete, and agent work that traces to the model commit it was built from). Weft, an open-source thought experiment built on sysml-toolkit and holonic, derives an RDF graph from SysML v2 textual notation in git and ships SHACL shapes for project policy. The paper describes a planned demonstration on F Prime requirement SVC-COMQUEUE-013 and a planned measurement of how completely agents recover F Prime's requirement-to-test links. It closes with two conditions for trusting such a thread (links that survive ordinary edits to the model, and validation that shows its shapes reached the graph), and with the spike measurements in which neither held by default.

## 1 Introduction

Spec-driven development gives an AI coding agent a written specification, which in GitHub's Spec Kit [11] is a Markdown file (`spec.md`) written from a template. An agent therefore reads requirements, interfaces, and verification obligations as prose, and a tool relates the agent's output to them only by matching strings.

An MBSE process already produces a richer specification. SysML v2 gives it a textual notation that git can hold and a standard route into RDF [12], because OMG's published JSON schema gives each metaclass an IRI [13] and the SysML v2 API defines a JSON-LD serialization [14]. On an RDF graph, SHACL [15] validates the specification and PROV-O [16] records the provenance of work done on it. Each of the four outcomes this paper examines depends on structure that a model holds as data and a Markdown document holds only as prose.

Weft [1] is an open-source thought experiment, licensed under Apache-2.0, that carries the graph contract of specl [9] to SysML v2. It builds on sysml-toolkit [3] for parsing and checking and on holonic [7] for organizing RDF graphs. Its package derives an RDF graph from SysML v2 textual notation and ships SHACL shapes for project policy. Only its test suite runs those shapes (R4.5, R4.6), and the `validate` tool is planned (R9.2, zwelz3/weft#90 [17]). No module of the package imports holonic. Each statement about Weft below cites the requirement in `docs/SPEC.md` [18], decision record, or issue behind it. Weft, holonic, and specl have one maintainer, who is the author of this paper.

## 2 Background

specl [9] translates Markdown specifications to RDF, validates them with SHACL, and treats every change to its graph contract (the IRIs minted, the triples emitted, and each property's range) as a data migration for its users [19].

OMG's JSON schema gives each KerML and SysML metaclass an `$id` of the form `https://www.omg.org/spec/SysML/20250201/<Metaclass>` [13]. sysml-toolkit [3], a Rust implementation of SysML v2 and KerML in the Open-MBEE organization, parses textual notation, checks the specification's validation constraints, and writes SysML v2 API JSON (decision 0002 [4]). It derives each element's identifier from its owner's identifier and a segment, which is the element's name, or its position when the element has no name or its name is taken [20].

holonic [7] organizes an RDF dataset into holons whose boundaries hold SHACL shapes and whose portals move data by SPARQL CONSTRUCT queries, and it records a traversal given an agent IRI in PROV-O (decision 0003 [8]). The Model Context Protocol (MCP) [21] lets an agent runtime call a server's tools, and its stdio transport needs no network server.

## 3 Approach

### 3.1 The derivation and the profile

The four outcomes rest on one derivation, which is built except for the ordered-list representation of R2.5. It maps each element of the toolkit's JSON to one RDF node typed with its metaclass's `$id` (R2.1) and emits every reference as an IRI (R2.2). Elements are minted under the project's configured base, an element that a library package owns under that package's base (decision 0014 [22]), and a requirement from its declared short name (R2.3, decision 0008 [23]). A test model of 663 elements derives to 15,649 triples [24]. Weft emits no metaclass hierarchy, and its OWL export relates exported library classes by `rdfs:subClassOf` (`src/weft/ontology.py` in [1]).

The profile package `WeftProfile` ships with seven SHACL shapes (R4.6, [25]). Its trace metadata, `TraceLinks`, holds keys such as `test:<identifier>`, which the derivation resolves through the project's configuration and emits as IRI objects of OSLC requirements management link properties [26] (R4.2, decision 0013 [27]). Figure 1 shows the planned parts around them.

![Weft's architecture, built parts solid and planned parts dashed.](figures/architecture.svg)

**Figure 1.** Weft's architecture. Solid borders mark built parts and existing inputs. Dashed borders mark planned parts, including the agents, which depend on the planned service (R9) and intents (R7). sysml-toolkit also lints and transforms models. holonic provides holons, portals, membrane validation, and PROV-O records of traversals at the pinned commit, and Weft's holons are planned. At that commit, membrane validation does not apply the profile's shapes (Section 6.2).

### 3.2 The four outcomes

A verification gap is a requirement that declares how it is verified and has no evidence that it is. The requirement is in the model and its tests are in the source tree, and each link between them in Weft's graph is an object property, so a gap is an absent triple that a SPARQL query detects. The trace links are built. The projection, the adapters, the per-ref version holons, and the gap analysis are planned (R3.1, R5, R6.1, R8.2; zwelz3/weft#37, #38, #39, #41 [17]).

An agent that writes SysML v2 needs checks to run before a person reads its draft. sysml-toolkit's check enforces well-formedness, and Weft's policy shapes enforce what the thread needs from a well-formed model (AGENTS.md rule 6 [1]). At Violation severity, a requirement that a thread link points at must have a declared short name, because a link to a derived identifier breaks on a rename (decision 0008 [23]). At Warning severity, every thread requirement needs a short name, a verification method, and a verification case, so a requirement written without a method passes the toolkit's checks and draws the Warning. The capture tools and `validate` are planned (R9.1, R9.2; zwelz3/weft#42, #90 [17]), and a person reviews the agent's change in its pull request (decision 0001 [28]).

An agent connected to an open query endpoint receives whatever its queries return, and nothing checks that against what its task needs. Decision 0010 [29] states that need as an intent, a SHACL shape graph with one CONSTRUCT query per input. A run traverses each input into a working holon bounded by the intent's shapes and returns no content when its membrane report holds a Violation (R7.1, R9.3). The model holon, the intents, and the runner are planned (R6.2, R7; zwelz3/weft#39, #40, #43 [17]). The verification task intent holds a requirement with its method, its component, that component's dictionary rows, and its tests (R7.3, [30]). At tier 0 an intent directs an agent and does not control it [31].

A ref names a model state only until it moves, so each version holon records the commit its ref resolved to (R6.1). R7.1 has the runner traverse each input with an agent IRI minted under the project's base. holonic records each traversal as a PROV-O activity of that agent, so a proposed test traces to the agent and the commit it read. This outcome is planned (zwelz3/weft#39, #40 [17]).

## 4 Demonstration

Weft's stand-in data under `data/fprime-comccsds/` is taken from NASA's F Prime flight software framework (Apache License 2.0 [32]) at `433db6e`, for its `Svc::ComQueue` component [33]. It holds 20 requirements, 35 dictionary rows generated with FPP's `fpp-to-dict` [34], the 31 ComQueue unit tests, and five commits with the requirement rows and tests each one added. The stand-in model in `models/fprime-comccsds/` restates F Prime's FPP structure in SysML v2 (20 requirements, 23 `satisfy` claims, and no requirement decomposition, allocation, or `interface def`) and passes `sysmlv2 check --strict` with no finding.

The demonstration replays F Prime pull request 6174 (`fa2fe56`), which added requirement SVC-COMQUEUE-013 with four drop-count telemetry channels and five tagged unit tests. The model is committed as a base ref without the requirement (`659059a`) and a capture that adds it (`59fe8e9`), so a live capture recreates a change with a known answer (Figure 2). The stand-in data postdates the pull request, so the demonstration pairs the captured ref with a test inventory extracted at `fa2fe56`'s parent, in which no test traces to the requirement (work item 3 of the proposal [10], zwelz3/weft#38 [17]).

![The thread for SVC-COMQUEUE-013 at main.](figures/thread-svc-comqueue-013.svg)

**Figure 2.** The thread for SVC-COMQUEUE-013 at `main`. Solid elements are in the stand-in model at `59fe8e9` [33]. Dashed ones are in graphs the spike builds [35], which the package does not build yet (R5.1, R5.2). Dotted lines mark the absent verification case (the gap). The dash-dot box is the planned extraction of work item 3.

The proposal [10] lists the planned demonstration's steps, from the capture of SVC-COMQUEUE-013 to a development agent's proposed tests, with their work items and fallback levels.

## 5 Evaluation and results

### 5.1 Results obtained

Spike 1 measured how sysml-toolkit 0.10.2's identifiers change under seven edits to a 507-element model (M1 [35], Figure 3). An edit confined to named elements changed only the edited subtree. An edit that added or removed a member above the model's six `satisfy` usages changed or reassigned a quarter of the identifiers of untouched elements (126 of 507 for an insertion, 126 of 497 for the move of requirement REQ-005 to another package, and 126 of 503 for the toolkit's extract refactoring). Each `satisfy` usage has a positional identifier, because the requirement it references already holds the name the usage would take, and a positional identifier shifts with its siblings and can pass to another element. M2 converted one project from two checkout paths, and the runs shared none of the 507 identifiers.

![Identifiers changed or reassigned per edit.](figures/identifier-churn.svg)

**Figure 3.** Identifiers changed or reassigned per edit, sysml-toolkit 0.10.2, scheme 2. M1 counts every element's identifier and does not separate requirements. Data from `spike/measurements/m1.json` and `m2.json` [35], drawn by `docs/outreach/figures/identifier_churn.py`.

Spike 1 also loaded shapes derived from the model's definitions as the boundary of a holon over the normative graph. The shapes targeted the OWL export's classes while the graph was typed with OMG's metaclass IRIs, so no shape selected a focus node and the membrane conformed. holonic's untargeted-node report (zwelz3/holonic#54 [17]) listed all 507 typed nodes. In spike 2, with `cga:untargetedTypeSeverity sh:Violation` declared, the holon's health became compromised while `conforms` stayed true (Table 2).

**Table 2.** Nodes targeted on the normative graph in the spikes, from `spike/RESULTS.md` and `spike/holons/test_load_holons.py` [35].

| Run | Shapes | Typed nodes | Untargeted | `conforms` | Health |
|---|---|---|---|---|---|
| Spike 1, step 7 | Derived from the model, targeting OWL export classes | 507 | 507, at Info | true | intact |
| Spike 2, step 1 | The same, regenerated | 630 | 630, at Violation | true | compromised |
| Spike 2, step 2 | Three hand-written shapes over OMG's metaclass IRIs | 630 | 612, at Info | true | intact |

The spikes' ontology export covered 16 of 16 declared definitions as `owl:Class` and 9 of 11 nested typed features as `owl:ObjectProperty` (the two missed are scalar-valued), and 19 of 19 definitions on spike 2's extended model [35].

On the F Prime stand-in, the spike's gap analysis listed all 20 requirements as having no verification case, because the model holds none [35]. 9 of the 31 ComQueue unit tests reached a requirement, 5 by a `REQUIREMENT` tag and 4 through the commit that added them with a requirement row. Shapes derived from the model caught 10 of 13 faults injected into the dictionary table. No shape targeted a record re-kinded to a kind the model does not define, and holonic's untargeted-node report under `fail_on_breach` named it, which brought the count to 11 of 13.

### 5.2 Results to come

The measurement, fixed before any run [10], asks how completely an agent recovers F Prime's own requirement-to-test links from the 31 unit tests with their `REQUIREMENT(...)` tags and `COMMENT(...)` lines removed, against the 9 links that F Prime's commits record for SVC-COMQUEUE-011 to 013. Recall is the primary metric, because the ground truth is partial.

[PARAMETER: the language model, agent runtime, prompt, and runs per arm, fixed before the first run of work item 11.]

[RESULT: recall of the 9 links, links outside the ground truth (confirmed and unconfirmed), context consumed, and tool calls for arms A, B, and C of [10], pending work item 11, reported whichever arm does best.]

[RESULT: the development agent's proposed test cases for SVC-COMQUEUE-013 compared with F Prime's five tests, pending work items 8 to 10.]

[RESULT: M1's churn re-measured on sysml-toolkit 0.13.0 with the patch series applied, pending work item 12.]

[RESULT: the untargeted-node report for the stand-in's version holon under the profile's shapes, pending R6.3, work item 2, and the holonic dependency zwelz3/weft#90 records (Section 6.2).]

## 6 Conditions for trusting the thread

### 6.1 Links that survive ordinary edits to the model

When an edit changes an element's IRI, a link held outside the model points at nothing or at another element. Validating the edited model does not report it, so Weft identifies the elements the thread links to by what an author writes. A requirement's IRI is `{base}requirement/{short name}`, where `{base}` is the base of the nearest library package that owns it, or else the project's base (decisions 0008 [23] and 0014 [22]). The IRI survives a rename and a move between packages that share a base, and it changes on a move across a library package's base, as M1's move of REQ-005 into a library package does. The derivation also passes the toolkit project-relative source names, and a test asserts that one project checked out at two paths derives isomorphic graphs (R2.4). These parts are built.

Every other element keeps the toolkit's identifier, including the unstable `satisfy` claims, which the planned projection identifies by their two ends (R3.1, decision 0008 [23]). Identifiers that follow the source text through edits need a toolkit patch (decision 0011 [6]), whose design is specified (R11.1 to R11.3, [20]) and not yet written (zwelz3/weft#45 [17]).

### 6.2 Validation that shows its shapes reached the graph

A SHACL report with no result says that no focus node failed a constraint, and it says nothing about whether any shape selected one. Each vacuous run in Table 2 took the shapes' class IRIs and the graph's from different sources. Weft's profile shapes select focus nodes with SPARQL targets [36] over the metaclass IRIs the derivation emits, both read from one generated table (R2.1, decision 0012 [37]). A test asserts that each Violation-severity shape selects a focus node in the corpus model's derivation and that the corpus conforms with an empty report (R4.5). While the test proves reach on a corpus written to exercise every stereotype and trace property (R4.4), it proves nothing about reach on a user's model.

The planned guard is a count, in `validate`'s report, of the focus nodes each policy node shape selects in the version holon (R9.2, work item 7, zwelz3/weft#90 [17]). R6.3 requires membrane validation of a version holon to apply the policy shapes (zwelz3/weft#39 [17]). At the pinned holonic `48e4778`, membrane validation runs pyshacl without SHACL Advanced Features, so it applies no shape with a SPARQL target. holonic's untargeted-node report returns nothing when a shape uses a SPARQL target. A version holon bounded by the profile's shapes would therefore conform with no untargeted node whatever the model holds, which is a third instance of the vacuous pass. The guard and R6.3 both depend on resolving this, which zwelz3/weft#90 tracks as open. The severity Weft's holons declare for untargeted nodes is also open (OQ6 [38]).

## 7 Related work

Flexo MMS [39] versions RDF with a SPARQL endpoint per ref, and flexo-mms-sysmlv2 [40] implements the SysML v2 API on it. Decision 0001 [28] keeps git as the record, because making Flexo the record requires every user to deploy a model server. Decision 0015 [41] plans a one-way mirror into Flexo as an optional extension. At `develop` commit `6fbd8c4` [40], Flexo types each element with one class and mints `urn:sysmlv2:element:<id>` on every deployment, while Weft types it with OMG's `$id` and mints its IRI under the project's base [24, 42].

Hydra [43], VoID [44], and TREE [45] describe how linked data is fetched. ODRL [46] governs access by purpose. An intent instead states what a process requires (decision 0010 [29]).

## 8 Limitations and next steps

Every Weft term is labeled draft until zwelz3/weft#15 [17] chooses the vocabulary's namespace. The demonstration rests on one component, a model written from FPP rather than ahead of it, and a pairing of refs and data that F Prime's history does not contain. The profile corpus in `models/profile-corpus/` exercises the decomposition and `interface def` the stand-in lacks, and no model in the repository uses allocation. The measurement's language model is not open source, which the call allows [2].

## Acknowledgments

[ACKNOWLEDGMENTS: contributors, reviewers, and funding, to be written by the maintainer.]

## References

Repository paths are relative to the root of the repository named. Weft records cited by path are read at `10f44b6`.

1. Weft. `https://github.com/zwelz3/weft`, `main` at commit `10f44b69f17db7601d5f2fe7790452f13a6e1158`. Apache-2.0. Includes `AGENTS.md` (working rules) and `src/weft/ontology.py` (the OWL export).
2. OpenMBEE Workshop 2027 call for contributions, read from a saved copy of `https://easychair.org/cfp/openmbee2027` on 2026-12-01, and the workshop website's source, `Open-MBEE/openmbee-workshops.github.io` at commit `a3123dc`, as recorded in [10].
3. sysml-toolkit. `https://github.com/Open-MBEE/sysml-toolkit`, release 0.13.0 at commit `c8d256bdf6638d3f867e61850df332da43a0f9e9`. Apache-2.0. Includes `IDS.md` and `tools/fetch-spec-refs.pins`.
4. Decision 0002, sysml-toolkit for parsing, checking, and interchange. `docs/decisions/0002-sysml-toolkit-for-parsing-and-checking.md` in [1].
5. Toolkit patch series. `toolkit/patches/` and `toolkit/patches/README.md` in [1] (patches `0001` to `0003`).
6. Decision 0011, toolkit patches. `docs/decisions/0011-toolkit-patches.md` in [1].
7. holonic. `https://github.com/zwelz3/holonic`, pinned at commit `48e4778be2fd8700cf7b0c6fba3b6d73b0966f8d`. MIT.
8. Decision 0003, holonic for graph organization. `docs/decisions/0003-holonic-for-graph-organization.md` in [1].
9. specl. `https://github.com/zwelz3/specl`, release 1.0.0 at commit `94db7f63e35a8370108a387df4f610133c35bec3`. MIT.
10. OpenMBEE Workshop 2027 submission proposal. `docs/outreach/openmbee-2027-proposal.md` in [1], which holds the submitted abstract and the plan of the talk (merged in `https://github.com/zwelz3/weft/pull/83` and revised in `https://github.com/zwelz3/weft/pull/85`, merged as `d68c7f2`, and in `https://github.com/zwelz3/weft/pull/91`, merged as `10f44b6`).
11. GitHub Spec Kit. `https://github.com/github/spec-kit`, `main` at commit `be0c8d65066b576ddf734ea7a58db0b45c0e0b0f`, read on 2026-12-06. MIT. `spec-driven.md` describes spec-driven development; `templates/spec-template.md` and `templates/commands/specify.md`, which writes the specification to `spec.md`.
12. RDF 1.1 Concepts and Abstract Syntax. W3C Recommendation, 25 February 2014. `https://www.w3.org/TR/rdf11-concepts/`. The date and short name were read from the RDF-star Working Group's source repository `https://github.com/w3c/rdf-concepts` at `4a2f1d94e3cd035f0c230b482febc08612e68a1c`, where RDF 1.2 Concepts is an editor's draft with a Candidate Recommendation snapshot of March 2026 (`publication-snapshots/CR-2026-03`); the TR page was not reachable from the drafting environment.
13. Object Management Group. SysML v2 JSON schema, metamodel revision 20250201. `https://www.omg.org/spec/SysML/20250201/SysML.json`, SHA-256 `bb0d8af159cf2cbe4a0df4ed6b903505a57e33d047068e5a50a7008a18d546c5` (after line ends are folded to LF), as pinned in `tools/fetch-spec-refs.pins` in [3]. Weft's table generated from it is `src/weft/data/sysml-metaclasses.json` in [1].
14. OMG SysML v2 API and Services, JSON-LD contexts, as surveyed in OQ16 of [38]. [REF: OMG document number and URL; the repository describes the contexts and does not cite a URL.]
15. Shapes Constraint Language (SHACL). W3C Recommendation, 20 July 2017. `https://www.w3.org/TR/shacl/`; namespace `http://www.w3.org/ns/shacl#`. The date and short name were read from `https://github.com/w3c/data-shapes` at `bbd8296379a019802b014ccf8d8597089bf8354d` (`shacl12-core/index.html`); the TR page was not reachable from the drafting environment.
16. PROV-O: The PROV Ontology. W3C Recommendation, 30 April 2013. `http://www.w3.org/TR/2013/REC-prov-o-20130430/`; namespace `http://www.w3.org/ns/prov#`. The dated URL was read from the PROV overview note in `https://github.com/w3c/prov` at `aa82bd71b6bb1f7b735bf3f7f5b948fae87764f0`; the TR page was not reachable from the drafting environment.
17. Weft and holonic issues and pull requests. An identifier zwelz3/weft#N resolves at `https://github.com/zwelz3/weft/issues/N` (or `/pull/N`), and zwelz3/holonic#N at `https://github.com/zwelz3/holonic/pull/N`; read on 2026-12-06.
18. Weft build plan. `docs/SPEC.md` in [1], version 0.0.3.
19. specl working rules. `CLAUDE.md` in [9] at `94db7f6` (rules 1, 5, 7, 8, 10, and 11).
20. Toolkit identity patch series. `docs/plans/toolkit-identity-patch.md` in [1].
21. Model Context Protocol specification, revision 2026-07-28. `docs/specification/2026-07-28/` (including `basic/transports/stdio.mdx`) and `schema/2026-07-28/schema.ts` in `https://github.com/modelcontextprotocol/modelcontextprotocol` at `e1effa02221f6406a7ae04940df16801c9e16351`, read on 2026-12-06.
22. Decision 0014, library package element bases. `docs/decisions/0014-library-package-element-bases.md` in [1].
23. Decision 0008, the requirement stereotype. `docs/decisions/0008-requirement-stereotype.md` in [1].
24. Weft graph contract. `docs/graph-contract.md` in [1], contract version 0.4.0, including the sections IRI minting, Trace links, and Differences from Flexo's RDF.
25. Weft profile. `docs/profile.md`, `src/weft/library/WeftProfile.sysml`, and `src/weft/shapes/weft-profile.ttl` in [1].
26. OSLC Requirements Management Version 2.1, Part 2: Vocabulary. OASIS Standard (status `OS` in the source), with the publish date 21 June 2021 recorded there. `https://docs.oasis-open-projects.org/oslc-op/rm/v2.1/os/requirements-management-vocab.html`; namespace `http://open-services.net/ns/rm#`. Read from the source in `https://github.com/oslc-op/oslc-specs` at `829005202d921a90cf2ed8607f2c97917f66e018` (`specs/rm/`).
27. Decision 0013, trace metadata. `docs/decisions/0013-trace-metadata.md` in [1].
28. Decision 0001, git is the record. `docs/decisions/0001-git-is-the-record.md` in [1].
29. Decision 0010, the model holon. `docs/decisions/0010-model-holon.md` in [1], with its probe in `spike/holons/model_holon_probe.py`.
30. Example intents. `docs/plans/intent-examples.md` in [1].
31. Intent enforcement spike. `docs/plans/intent-enforcement-spike.md` in [1].
32. F Prime. `https://github.com/nasa/fprime`, commit `433db6e24b6509130ff50ebf7d27920ab60b04e8`, with pull request 6174 merged as commit `fa2fe5654e386171111cc659cefaa13afd4e9e09`. Apache-2.0.
33. F Prime ComCcsds stand-in data and model. `data/fprime-comccsds/` (with its `README.md` and `generate.py`) and `models/fprime-comccsds/` in [1], with the model committed as `659059a23f926084db5d826b4342a9e156df8cd4` and `59fe8e9fca405015b652983a3805d70608f6a534`.
34. FPP (F Prime Prime). `https://github.com/nasa/fpp`, release v4.0.0a2 (tag at commit `31912d56a6b188328e2173a6001876f64e5cac3f`), the version `generate.py` in [33] uses. Apache-2.0. The User's Guide, `docs/users-guide/Analyzing-and-Translating-Models.adoc`, describes `fpp-to-dict`; read at `main` commit `3dc48312f81b4b284530cb575aa8292b6d4b6fc8` on 2026-12-06.
35. Spike results. `spike/RESULTS.md` in [1] (spike 1 M1 to M6, spike 2 steps 1 to 4, and the F Prime ComCcsds results), with the measurement files in `spike/measurements/`, `spike/holons/BACKENDS.md`, `spike/holons/test_load_holons.py`, and `spike/fprime/`.
36. SHACL Advanced Features. W3C Working Group Note, 8 June 2017. `https://www.w3.org/TR/2017/NOTE-shacl-af-20170608/`. The dated URL was read from `https://github.com/w3c/data-shapes` at `bbd8296379a019802b014ccf8d8597089bf8354d`; the note itself was not reachable from the drafting environment.
37. Decision 0012, the metaclass table. `docs/decisions/0012-metaclass-table.md` in [1].
38. Weft open questions. `docs/OPEN-QUESTIONS.md` in [1] (OQ1 to OQ17).
39. Flexo MMS layer 1 service. `https://github.com/Open-MBEE/flexo-mms-layer1-service`. [REF: commit or release to cite; the repository records no review of it.]
40. flexo-mms-sysmlv2. `https://github.com/Open-MBEE/flexo-mms-sysmlv2`, `develop` at commit `6fbd8c424a90307c3fb529c8c270c4839e48cccd` (2026-11-10), including commit `8904367be5cd829f71b9a739fd5dcb55490a3f75`, which seeds the metaclass hierarchy (`src/main/kotlin/org/openmbee/flexo/sysmlv2/MetaclassHierarchy.kt`, `src/main/resources/sysml-metaclasses.ttl`), and `src/main/kotlin/org/openmbee/flexo/sysmlv2/Namespaces.kt`.
41. Decision 0015, the Flexo MMS mirror as an optional extension. `docs/decisions/0015-flexo-mirror-extension.md` in [1], merged in `https://github.com/zwelz3/weft/pull/84` and revised in `https://github.com/zwelz3/weft/pull/87`.
42. Report to the flexo-mms-sysmlv2 maintainers. `docs/outreach/flexo-sysmlv2-rdf.md` in [1], re-verified at [40]'s commit `6fbd8c4` in `https://github.com/zwelz3/weft/pull/87` (merged as `5f12b0650d1462f7f0fc7c8b0a2d162dcbe61121`); decision 0015 [41] records the maintainer's decision to file it.
43. Hydra Core Vocabulary. Hydra W3C Community Group, living document, 4 November 2023. `https://www.hydra-cg.com/spec/latest/core/`. Read from `spec/latest/core/index.html` in `https://github.com/HydraCG/Specifications` at `ee1ee15a4245bf6bc040500502fad4bbb3a22cd6`.
44. Describing Linked Datasets with the VoID Vocabulary. W3C Interest Group Note. [REF: URL and date; not fetched, because the drafting environment does not reach w3.org and no source repository was found.]
45. The TREE hypermedia specification. W3C TREE Community Group, draft (status `w3c/CG-DRAFT`). `https://w3id.org/tree/specification`. Read from `01-tree-specification.bs` in `https://github.com/TREEcg/specification` at `83b943a53277ecd36c936c293406bc354419062a`.
46. ODRL Vocabulary and Expression 2.2. W3C Recommendation, 15 February 2018. `https://www.w3.org/TR/2018/REC-odrl-vocab-20180215/`, which defines the `odrl:purpose` constraint operand. Read from `snapshots/REC-odrl-vocab-20180215/index.html` in `https://github.com/w3c/poe` at `944ab42f8f1440cecaa4f57ebc13018312b00c6b`.
