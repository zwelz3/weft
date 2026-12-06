# How MBSE and RDF technologies combine for spec-driven development and the digital thread

**Author.** [AUTHOR: the maintainer's name, affiliation, and contact address]

**Keywords.** SysML v2; model-based systems engineering; digital thread; RDF; SHACL; PROV-O; AI-assisted development; spec-driven development; Model Context Protocol; F Prime

**Status.** Draft of the technical paper on Weft [7] that accompanies the abstract submitted to the OpenMBEE Workshop 2027 (OMBEE27) on 2026-12-05 [46]. Results already obtained name the repository file, pull request, or comment that holds them. A result that waits on planned work is a placeholder that names its work item, and the parts of the paper that describe planned work are a plan until that work ships (AGENTS.md rule 10 [7]).

**Repository state.** Weft `main` at `5dd998a`, read on 2026-12-06 [7]. sysml-toolkit 0.13.0 at commit `c8d256b` [12, 13], built with patches `0001` to `0004` [33, 34]. holonic pinned at commit `d82da73` [15, 16]. specl 1.0.0 [8].

**Talk plan.** The submitted abstract and the plan of the talk on `main` [31].

## Talk abstract

The abstract submitted to the workshop, unedited.

> While spec-driven development usually gives AI coding agents a Markdown specification, an MBSE process already produces a richer specification (requirements decomposed with a verification method each, interface definitions, allocation of function to components, and reviews that approve them). SysML v2 gives that specification a standard route into RDF, because OMG's published schema gives each metaclass an IRI and the SysML v2 API defines a JSON-LD serialization. This talk discusses and demonstrates four outcomes an MBSE process and RDF technologies (RDF, SHACL, and PROV-O) give spec-driven development and the digital thread: verification gaps found by a query over the thread, agent-written requirements checked before a person reviews them, task context that an agent receives only when it is complete, and agent work that traces to the model commit it was built from. Weft, an open-source thought experiment built on sysml-toolkit and holonic, derives an RDF graph from SysML v2 textual notation in git, types each element with OMG's metaclass IRI, and validates project policy over the graph with SHACL, carrying the graph contract of specl (a specification language for agent-driven software development) to SysML v2. Its planned design links the graph to the tests, commits, and instance data around the model and serves it to agents through one MCP service, where holonic assembles and validates what each task requests and records the run in PROV-O. The demonstration replays the pull request to NASA's F Prime flight software framework that added requirement SVC-COMQUEUE-013 with its drop-count telemetry and five unit tests. An agent captures the requirement, the thread shows the verification gap it opens, and a development agent given the service's answer proposes tests, which are compared with the ones F Prime's developers wrote. A measurement compares how completely agents recover F Prime's own requirement-to-test links from the service's answer, from F Prime's Markdown design document, and from the source tree, and the talk reports the result whichever source does best. The talk closes with two conditions a team has to meet before it can trust such a thread: links that survive ordinary edits to the model, and validation that shows its shapes reached the graph.

## Abstract

Spec-driven development gives AI coding agents a written specification, and an MBSE process already produces a richer one. This paper examines four outcomes that an MBSE process and RDF technologies (RDF, SHACL, and PROV-O) give spec-driven development and the digital thread (verification gaps found by a query over the thread, agent-written requirements checked before a person reviews them, task context that an agent receives only when it is complete, and agent work that traces to the model commit it was built from). Weft, an open-source thought experiment built on sysml-toolkit and holonic, derives an RDF graph from SysML v2 textual notation in git, projects it into the terms of the thread's queries, reads a component dictionary and a project's tests into RDF, and ships SHACL shapes for project policy. The paper describes a planned demonstration on F Prime requirement SVC-COMQUEUE-013 and a planned measurement of how completely agents recover F Prime's requirement-to-test links. It closes with two conditions for trusting such a thread (links that survive ordinary edits to the model, and validation that shows its shapes reached the graph), and with the spike measurements in which neither held by default.

## 1 Introduction

Spec-driven development gives an AI coding agent a written specification, which in GitHub's Spec Kit [1] is a Markdown file (`spec.md`) written from a template. An agent therefore reads requirements, interfaces, and verification obligations as prose, and a tool relates the agent's output to them only by matching strings.

An MBSE process already produces a richer specification. SysML v2 gives it a textual notation that git can hold and a standard route into RDF [2], because OMG's published JSON schema gives each metaclass an IRI [3] and the SysML v2 API defines a JSON-LD serialization [4]. On an RDF graph, SHACL [5] validates the specification and PROV-O [6] records the provenance of work done on it. Each of the four outcomes this paper examines depends on structure that a model holds as data and a Markdown document holds only as prose.

Weft [7] is an open-source thought experiment, licensed under Apache-2.0, that carries the graph contract of specl [8] to SysML v2. Its package derives an RDF graph from SysML v2 textual notation, derives from that graph the projection the thread's queries run on, and ships SHACL shapes for project policy. Only its test suite runs those shapes (R4.5, R4.6). The `validate` tool is planned (R9.2, zwelz3/weft#90 [9]). Its adapters read a component dictionary, a test inventory, and test results into RDF graphs (R5.1 to R5.3). No module of the package imports holonic. Each statement about Weft below cites the requirement in `docs/SPEC.md` [10], decision record, or issue behind it. Weft, holonic, and specl have one maintainer, who is the author of this paper.

## 2 Background

specl [8] translates Markdown specifications to RDF, validates them with SHACL, and treats every change to its graph contract (the IRIs minted, the triples emitted, and each property's range) as a data migration for its users [11].

OMG's JSON schema gives each KerML and SysML metaclass an `$id` of the form `https://www.omg.org/spec/SysML/20250201/<Metaclass>` [3]. sysml-toolkit [12], a Rust implementation of SysML v2 and KerML in the Open-MBEE organization, parses textual notation, checks the specification's validation constraints, and writes SysML v2 API JSON (decision 0002 [13]). It derives each element's identifier from its owner's identifier and a segment, which is the element's name, or its position when the element has no name or its name is taken [14].

holonic [15] organizes an RDF dataset into holons whose boundaries hold SHACL shapes and whose portals move data by SPARQL CONSTRUCT queries (decision 0003 [16]). The Model Context Protocol (MCP) [17] lets an agent runtime call a server's tools, and its stdio transport needs no network server.

## 3 Approach

### 3.1 The derivation and the profile

The four outcomes rest on one derivation, which is built. It maps each element of the toolkit's JSON to one RDF node typed with its metaclass's `$id` (R2.1) and emits every reference as an IRI (R2.2). Elements are minted under the project's configured base, an element that a library package owns under that package's base (decision 0014 [18]), and a requirement from its declared short name (R2.3, decision 0008 [19]). A test model of 663 elements derives to 15,649 triples [20], and the F Prime model of Section 4, with 2,965 elements, to 70,212 triples (zwelz3/weft#92 [9]). Only R2.5's choice of representation for ordered properties other than `ownedRelationship` is still open.

The projection restates the normative graph in the thread's terms (R3.1, R3.3, zwelz3/weft#93 [9]). One SPARQL CONSTRUCT query per term group, in `src/weft/construct/`, derives the requirements with declared short names, the components, the `satisfy` claims, and the verification links, in a vocabulary labeled draft (R3.2, [20]). A concern counts as a requirement (decision 0008 [19]). Each claim carries as `proj:verdict` the verdict of sysml-toolkit's `verify`, which toolkit patch `0004` exposes to the Python bindings [20]. The five thread queries in `queries/` run on the projection. The test model projects to 53 triples, the F Prime model to 158, and the profile's corpus model to 36 [20].

The profile package `WeftProfile` ships with seven SHACL shapes (R4.6, [21]). Its trace metadata, `TraceLinks`, holds keys such as `test:<identifier>`, which the derivation resolves through the project's configuration and emits as IRI objects of OSLC requirements management link properties [22] (R4.2, decision 0013 [23]). Figure 1 shows the planned parts around them.

![Weft's architecture, built parts solid and planned parts dashed.](figures/architecture.svg)

**Figure 1.** Weft's architecture. Solid borders mark built parts and existing inputs. Dashed borders mark planned parts, including the agents, which depend on the planned service (R9) and intents (R7). holonic provides holons, portals, membrane validation, and PROV-O records of traversals at the pinned commit. At that commit, membrane validation applies the profile's shapes. At the previous pin it did not (Section 6.2).

### 3.2 The four outcomes

A verification gap is a requirement that declares how it is verified and has no evidence that it is. The requirement is in the model and its tests in the source tree, and each link between them in Weft's graph is an object property, so a gap is an absent triple that a SPARQL query detects. The trace links, the projection, and the adapters are built. The projection's queries find the gaps that the model alone shows (Section 5.1). The adapters read the dictionary, the test inventory, and test results into the graphs that source holons will hold (zwelz3/weft#96 [9]). The source holons that hold those graphs (R5.1 to R5.3, R6.2), the per-ref version holons (R6.1), and the gap analysis over the linked tests (R8.2) are planned (zwelz3/weft#39, #41 [9]).

In the planned capture path, sysml-toolkit's check enforces well-formedness before a person reads an agent's SysML v2 draft. Weft's policy shapes then enforce what the thread needs from a well-formed model (AGENTS.md rule 6 [7]). At Violation severity, a requirement that a thread link points at must have a declared short name, because a link to a derived identifier breaks on a rename (decision 0008 [19]). At Warning severity, every thread requirement needs a short name, a verification method, and a verification case, so a requirement written without a method passes the toolkit's checks and draws the Warning. The capture tools and `validate` are planned (R9.1, R9.2; zwelz3/weft#42, #90 [9]). A person reviews the agent's change in its pull request (decision 0001 [24]).

An agent connected to an open query endpoint receives whatever its queries return, and nothing checks that against what its task needs. Decision 0010 [25] states that need as an intent, a SHACL shape graph with one CONSTRUCT query per input. A run traverses each input into a working holon bounded by the intent's shapes and returns no content when its membrane report holds a Violation (R7.1, R9.3). The model holon, the intents, and the runner are planned (R6.2, R7; zwelz3/weft#39, #40, #43 [9]). The verification task intent holds a requirement with its method, its component, that component's dictionary rows, and its tests (R7.3, [26]). At tier 0 an intent directs an agent and does not control it [27].

A ref names a model state only until it moves, so each version holon records the commit its ref resolved to (R6.1). R7.1 has the runner traverse each input with an agent IRI minted under the project's base. holonic records each traversal as a PROV-O activity of that agent, so a proposed test traces to the agent and the commit it read. This outcome is planned (zwelz3/weft#39, #40 [9]).

## 4 Demonstration

Weft's stand-in data under `data/fprime-comccsds/` is taken from NASA's F Prime flight software framework (Apache License 2.0 [28]) at `433db6e`, for its ComCcsds subtopology and the `Svc::ComQueue` component in it [29]. It holds 20 requirements, 35 dictionary rows generated with FPP's `fpp-to-dict` [30], the 31 ComQueue unit tests, and five commits with the requirement rows and tests each one added. The stand-in model in `models/fprime-comccsds/` restates F Prime's FPP structure in SysML v2 (20 requirements, 23 `satisfy` claims, and no requirement decomposition, allocation, or `interface def`) and passes `sysmlv2 check --strict` with no finding.

The demonstration replays F Prime pull request 6174 (`fa2fe56`), which added requirement SVC-COMQUEUE-013 with four drop-count telemetry channels and five tagged unit tests. The model is committed as a base ref without the requirement (`659059a`) and a capture that adds it (`59fe8e9`), so a live capture recreates a change with a known answer (Figure 2). The stand-in data postdates the pull request, so the demonstration pairs the captured ref with a test inventory to be extracted at `fa2fe56`'s parent, in which no test traces to the requirement (work item 3 of the proposal [31], zwelz3/weft#99 [9]).

![The thread for SVC-COMQUEUE-013 at main.](figures/thread-svc-comqueue-013.svg)

**Figure 2.** The thread for SVC-COMQUEUE-013 at `main`. Solid elements are in the stand-in model at `59fe8e9` [29]. Dashed ones are in graphs the spike builds [32]. The package's adapters build the dictionary rows and the five tagged tests, linked by their own terms `dict:definedBy` and `tst:taggedWith` (R5.1, R5.2, [20]). No adapter builds the commit's two links. The test result adapter links the five tests to the commit by `tst:ranAt`. Dotted lines mark the absent verification case (the gap). The dash-dot box is the planned extraction of work item 3.

The proposal [31] lists the planned demonstration's steps, from the capture of SVC-COMQUEUE-013 to a development agent's proposed tests, with their work items and fallback levels.

## 5 Evaluation and results

### 5.1 Results obtained

Spike 1 measured how sysml-toolkit 0.10.2's identifiers change under seven edits to a 507-element model (M1 [32], Figure 3). An edit confined to named elements changed only the edited subtree. An edit that added or removed a member above the model's six `satisfy` usages changed or reassigned a quarter of the identifiers of untouched elements (126 of 507 for an insertion, 126 of 497 for the move of requirement REQ-005 to another package, and 126 of 503 for the toolkit's extract refactoring). Each `satisfy` usage has a positional identifier, because the requirement it references already holds the name the usage would take, and a positional identifier shifts with its siblings and can pass to another element. M2 converted one project from two checkout paths, and the runs shared none of the 507 identifiers.

![Identifiers changed or reassigned per edit.](figures/identifier-churn.svg)

**Figure 3.** Identifiers changed or reassigned per edit, sysml-toolkit 0.10.2, scheme 2. M1 counts every element's identifier and does not separate requirements. Data from `spike/measurements/m1.json` and `m2.json` [32], drawn by `docs/outreach/figures/identifier_churn.py`.

Spike 1 also loaded shapes derived from the model's definitions as the boundary of a holon over the normative graph. The shapes targeted the OWL export's classes while the graph was typed with OMG's metaclass IRIs, so no shape selected a focus node and the membrane conformed. holonic's untargeted-node report (zwelz3/holonic#54 [9]) listed all 507 typed nodes. In spike 2, with `cga:untargetedTypeSeverity sh:Violation` declared, the holon's health became compromised while `conforms` stayed true (Table 2).

A check outside the test suite, described in zwelz3/weft#95 [9], bounds a holon with the profile's seven node shapes. Its interior is the corpus model's normative graph with the 26 declared short names removed. The check was re-run at `d81272c` (comment on zwelz3/weft#86 [9]). Its counts differ from those in zwelz3/weft#95, because zwelz3/weft#93 [9] added a concern, a component, and a second `satisfy` claim to the corpus. At holonic `48e4778` the membrane conformed with no result. At `d82da73` it reports 20 Violations and 6 Warnings, the counts pyshacl gives with SHACL Advanced Features on the same graph. On the unmodified graph the membrane conforms, and each node shape selects 6 to 14 focus nodes.

**Table 2.** Nodes targeted on the normative graph in the spikes, from `spike/RESULTS.md` and `spike/holons/test_load_holons.py` [32], and on the corpus model's graph without its short names, from the re-run at `d81272c` (comment on zwelz3/weft#86 [9]).

| Run | Shapes | Typed nodes | Untargeted | `conforms` | Health |
|---|---|---|---|---|---|
| Spike 1, step 7 | Derived from the model, over OWL export classes | 507 | 507, at Info | true | intact |
| Spike 2, step 1 | The same, regenerated | 630 | 630, at Violation | true | compromised |
| Spike 2, step 2 | Three hand-written, over OMG's metaclass IRIs | 630 | 612, at Info | true | intact |
| Corpus, holonic `48e4778` | The profile's seven node shapes, with SPARQL targets | 1,183 | none reported | true | intact |
| Corpus, holonic `d82da73` | The same | 1,183 | 1,156, at Info | false | compromised |

The spikes' ontology export covered 16 of 16 declared definitions as `owl:Class` and 9 of 11 nested typed features as `owl:ObjectProperty` (the two missed are scalar-valued), and 19 of 19 definitions on spike 2's extended model [32].

On the F Prime stand-in, the spike's gap analysis listed all 20 requirements as having no verification case, because the model holds none [32]. 9 of the 31 ComQueue unit tests reached a requirement, 5 by a `REQUIREMENT` tag and 4 through the commit that added them with a requirement row. Shapes derived from the model caught 10 of 13 faults injected into the dictionary table. No shape targeted a record re-kinded to a kind the model does not define, and holonic's untargeted-node report under `fail_on_breach` named it, which brought the count to 11 of 13. The package's projection of the model reproduces the model side of that gap analysis. `unverified-requirements.rq` returns all 20 requirements, and `requirement-satisfied-by.rq` returns the 23 `satisfy` claims (`src/weft/test/test_projection.py` in [7]). Each of the 23 claims carries the verdict `undecided`, because the model's requirements state their text as documentation and hold no constraint for `verify` to evaluate (the re-run at `d81272c`, comment on zwelz3/weft#86 [9]).

The package's adapters read the same stand-in files (`docs/graph-contract.md`, Adapters [20]; zwelz3/weft#96 [9]). The dictionary gives 35 entries in 140 triples, and its four drop-count channels are linked to `ComCcsds::comQueue`. The test inventory gives 31 tests in 67 triples, and its 5 tagged tests are linked to SVC-COMQUEUE-013 (`src/weft/test/test_adapters.py` in [7]). No adapter reads the 4 links through commits. A hand-written JUnit XML report of the 5 tagged tests (`data/fprime-comccsds/trace/test-results.xml`), read with the commit `fa2fe56` passed as an argument, gives 21 triples with each test's outcome.

### 5.2 Results to come

The measurement, fixed before any run [31], asks how completely an agent recovers F Prime's own requirement-to-test links from the 31 unit tests with their `REQUIREMENT(...)` tags and `COMMENT(...)` lines removed, against the 9 links that F Prime's commits record for SVC-COMQUEUE-011 to 013. Recall is the primary metric, because the ground truth is partial.

[PARAMETER: the language model, agent runtime, prompt, and runs per arm, fixed before the first run of work item 11.] [RESULT: recall of the 9 links, links outside the ground truth (confirmed and unconfirmed), context consumed, and tool calls for arms A, B, and C of [31], pending work item 11, reported whichever arm does best.]

[RESULT: the development agent's proposed test cases for SVC-COMQUEUE-013 compared with F Prime's five tests, pending work items 8 to 10.]

[RESULT: M1's churn re-measured on sysml-toolkit 0.13.0 with the patch series applied, pending work item 12.]

[RESULT: the untargeted-node report for the stand-in's version holon under the profile's shapes, pending R6.3 and work item 2 (zwelz3/weft#39 [9]). The holonic dependency this result had is met (Section 6.2).]

## 6 Conditions for trusting the thread

### 6.1 Links that survive ordinary edits to the model

A link held outside the model breaks without a report when an edit changes its target's IRI, so Weft identifies the elements the thread links to by what an author writes. A requirement's IRI is `{base}requirement/{short name}`, where `{base}` is the base of the nearest library package that owns it, or else the project's base (decisions 0008 [19] and 0014 [18]). The IRI survives a rename and a move between packages that share a base, and it changes on a move across a library package's base, as M1's move of REQ-005 into a library package does. A test asserts that one project checked out at two paths derives isomorphic graphs (R2.4). These parts are built. The normative graph keeps the toolkit's identifier for every other element, including each `satisfy` usage. The projection instead mints a `satisfy` claim from its two ends, as `{project base}satisfy/{requirement IRI}/{satisfying element IRI}`, with each end percent-escaped as a name (`docs/graph-contract.md`, IRI minting [20]). A test asserts that a claim's IRI survives the insertion of a member above it (R3.1, decision 0008 [19], zwelz3/weft#93 [9]). Identifiers that follow the source text through edits need a toolkit patch in `toolkit/patches/` [33] (decision 0011 [34]), whose design is specified (R11.1 to R11.3, [14]) and not yet written (zwelz3/weft#45 [9]).

### 6.2 Validation that shows its shapes reached the graph

A SHACL report with no result says only that no focus node failed a constraint. Each vacuous run of the spikes in Table 2 took the shapes' class IRIs and the graph's from different sources. Weft's hand-written profile shapes select focus nodes with SPARQL targets [35] over OMG's metaclass IRIs, which the derivation reads from its metaclass table (R2.1, decision 0012 [36]). No check compares the shapes' IRIs with that table. A test asserts that each Violation-severity shape selects a focus node in the corpus model's derivation and that the corpus conforms with an empty report (R4.5). While the test proves reach on a corpus written to exercise every stereotype and trace property (R4.4), it proves nothing about reach on a user's model. The planned guard is a count, in `validate`'s report, of the focus nodes each policy node shape selects in the version holon (R9.2, work item 7, zwelz3/weft#90 [9]). R6.3 requires membrane validation of a version holon to apply the policy shapes (zwelz3/weft#39 [9]). At holonic `48e4778`, which Weft pinned until zwelz3/weft#95 [9], membrane validation ran pyshacl without SHACL Advanced Features, so it applied no shape with a SPARQL target. Its untargeted-node report returned nothing for the whole boundary once any shape had a SPARQL target. A version holon bounded by the profile's shapes would therefore have conformed with no untargeted node whatever the model held, a third instance of the vacuous pass. zwelz3/holonic#100 [9], merged as `d82da73`, fixed it upstream. Membrane validation at that commit applies SPARQL-based targets, with any `sh:rule` triples removed, and the untargeted-node report covers them. `MembraneResult.focus_node_counts` gives the number of focus nodes each node shape selects. Weft pins holonic at `d82da73` (zwelz3/weft#95), so the holonic dependency of the guard and of R6.3 is met. Both remain planned. The last two rows of Table 2 show the vacuous pass at `48e4778` and its end at `d82da73`. The severity for untargeted nodes is also open (OQ6 [37]).

## 7 Related work

Flexo MMS [38] versions RDF with a SPARQL endpoint per ref, and flexo-mms-sysmlv2 [39] implements the SysML v2 API on it. Decision 0001 [24] keeps git as the record, because making Flexo the record requires every user to deploy a model server. Decision 0015 [40] plans an optional one-way mirror into Flexo. At `develop` commit `6fbd8c4` [39], Flexo mints `urn:sysmlv2:element:<id>` on every deployment [41]. Weft mints an element's IRI under the project's base [20]. Hydra [42], VoID [43], and TREE [44] describe how linked data is fetched. ODRL [45] governs access by purpose. An intent instead states what a process requires (decision 0010 [25]).

## 8 Limitations and next steps

Every Weft term is labeled draft until zwelz3/weft#15 [9] chooses the vocabulary's namespace. The demonstration rests on one component, a model written from FPP rather than ahead of it, and a pairing of refs and data absent from F Prime's history. The measurement's language model is not open source, which the call allows [46].

## Acknowledgments

[ACKNOWLEDGMENTS: contributors, reviewers, and funding, to be written by the maintainer.]

## References

Repository paths are relative to the root of the repository named. Weft records cited by path are read at `5dd998a`.

1. GitHub Spec Kit. `https://github.com/github/spec-kit`, `main` at commit `be0c8d65066b576ddf734ea7a58db0b45c0e0b0f`, read on 2026-12-06. MIT. `spec-driven.md` describes spec-driven development; `templates/spec-template.md` and `templates/commands/specify.md`, which writes the specification to `spec.md`.
2. RDF 1.1 Concepts and Abstract Syntax. W3C Recommendation, 25 February 2014. `https://www.w3.org/TR/rdf11-concepts/`. The date and short name were read from the RDF-star Working Group's source repository `https://github.com/w3c/rdf-concepts` at `4a2f1d94e3cd035f0c230b482febc08612e68a1c`, where RDF 1.2 Concepts is an editor's draft with a Candidate Recommendation snapshot of March 2026 (`publication-snapshots/CR-2026-03`); the TR page was not reachable from the drafting environment.
3. Object Management Group. SysML v2 JSON schema, metamodel revision 20250201. `https://www.omg.org/spec/SysML/20250201/SysML.json`, SHA-256 `bb0d8af159cf2cbe4a0df4ed6b903505a57e33d047068e5a50a7008a18d546c5` (after line ends are folded to LF), as pinned in `tools/fetch-spec-refs.pins` in [12]. Weft's table generated from it is `src/weft/data/sysml-metaclasses.json` in [7].
4. OMG SysML v2 API and Services, JSON-LD contexts, as surveyed in OQ16 of [37]. [REF: OMG document number and URL; the repository describes the contexts and does not cite a URL.]
5. Shapes Constraint Language (SHACL). W3C Recommendation, 20 July 2017. `https://www.w3.org/TR/shacl/`; namespace `http://www.w3.org/ns/shacl#`. The date and short name were read from `https://github.com/w3c/data-shapes` at `bbd8296379a019802b014ccf8d8597089bf8354d` (`shacl12-core/index.html`); the TR page was not reachable from the drafting environment.
6. PROV-O: The PROV Ontology. W3C Recommendation, 30 April 2013. `http://www.w3.org/TR/2013/REC-prov-o-20130430/`; namespace `http://www.w3.org/ns/prov#`. The dated URL was read from the PROV overview note in `https://github.com/w3c/prov` at `aa82bd71b6bb1f7b735bf3f7f5b948fae87764f0`; the TR page was not reachable from the drafting environment.
7. Weft. `https://github.com/zwelz3/weft`, `main` at commit `5dd998ad3749e829a0e17c0b3eceeec0dcf43bbb`. Apache-2.0. Includes `AGENTS.md` (working rules).
8. specl. `https://github.com/zwelz3/specl`, release 1.0.0 at commit `94db7f63e35a8370108a387df4f610133c35bec3`. MIT.
9. Weft and holonic issues and pull requests. An identifier zwelz3/weft#N resolves at `https://github.com/zwelz3/weft/issues/N` (or `/pull/N`), and zwelz3/holonic#N at `https://github.com/zwelz3/holonic/pull/N`; read on 2026-12-06. The comment on zwelz3/weft#86 that holds the re-run at `d81272c` is `https://github.com/zwelz3/weft/pull/86#issuecomment-7464373245`.
10. Weft build plan. `docs/SPEC.md` in [7], version 0.0.3.
11. specl working rules. `CLAUDE.md` in [8] at `94db7f6` (rules 1, 5, 7, 8, 10, and 11).
12. sysml-toolkit. `https://github.com/Open-MBEE/sysml-toolkit`, release 0.13.0 at commit `c8d256bdf6638d3f867e61850df332da43a0f9e9`. Apache-2.0. Includes `IDS.md` and `tools/fetch-spec-refs.pins`.
13. Decision 0002, sysml-toolkit for parsing, checking, and interchange. `docs/decisions/0002-sysml-toolkit-for-parsing-and-checking.md` in [7].
14. Toolkit identity patch series. `docs/plans/toolkit-identity-patch.md` in [7].
15. holonic. `https://github.com/zwelz3/holonic`, pinned at commit `d82da73a7659b22f321cf8cc95a027d26198200b`, the merge of zwelz3/holonic#100. MIT.
16. Decision 0003, holonic for graph organization. `docs/decisions/0003-holonic-for-graph-organization.md` in [7].
17. Model Context Protocol specification, revision 2026-07-28. `docs/specification/2026-07-28/` (including `basic/transports/stdio.mdx`) and `schema/2026-07-28/schema.ts` in `https://github.com/modelcontextprotocol/modelcontextprotocol` at `e1effa02221f6406a7ae04940df16801c9e16351`, read on 2026-12-06.
18. Decision 0014, library package element bases. `docs/decisions/0014-library-package-element-bases.md` in [7].
19. Decision 0008, the requirement stereotype. `docs/decisions/0008-requirement-stereotype.md` in [7].
20. Weft graph contract. `docs/graph-contract.md` in [7], contract version 0.6.0, including the sections IRI minting, Trace links, Projection vocabulary, Differences from Flexo's RDF, and Adapters.
21. Weft profile. `docs/profile.md`, `src/weft/library/WeftProfile.sysml`, and `src/weft/shapes/weft-profile.ttl` in [7].
22. OSLC Requirements Management Version 2.1, Part 2: Vocabulary. OASIS Standard (status `OS` in the source), with the publish date 21 June 2021 recorded there. `https://docs.oasis-open-projects.org/oslc-op/rm/v2.1/os/requirements-management-vocab.html`; namespace `http://open-services.net/ns/rm#`. Read from the source in `https://github.com/oslc-op/oslc-specs` at `829005202d921a90cf2ed8607f2c97917f66e018` (`specs/rm/`).
23. Decision 0013, trace metadata. `docs/decisions/0013-trace-metadata.md` in [7].
24. Decision 0001, git is the record. `docs/decisions/0001-git-is-the-record.md` in [7].
25. Decision 0010, the model holon. `docs/decisions/0010-model-holon.md` in [7], with its probe in `spike/holons/model_holon_probe.py`.
26. Example intents. `docs/plans/intent-examples.md` in [7].
27. Intent enforcement spike. `docs/plans/intent-enforcement-spike.md` in [7].
28. F Prime. `https://github.com/nasa/fprime`, commit `433db6e24b6509130ff50ebf7d27920ab60b04e8`, with pull request 6174 merged as commit `fa2fe5654e386171111cc659cefaa13afd4e9e09`. Apache-2.0.
29. F Prime ComCcsds stand-in data and model. `data/fprime-comccsds/` (with its `README.md` and `generate.py`) and `models/fprime-comccsds/` in [7], with the model committed as `659059a23f926084db5d826b4342a9e156df8cd4` and `59fe8e9fca405015b652983a3805d70608f6a534`.
30. FPP (F Prime Prime). `https://github.com/nasa/fpp`, release v4.0.0a2 (tag at commit `31912d56a6b188328e2173a6001876f64e5cac3f`), the version `generate.py` in [29] uses. Apache-2.0. The User's Guide, `docs/users-guide/Analyzing-and-Translating-Models.adoc`, describes `fpp-to-dict`; read at `main` commit `3dc48312f81b4b284530cb575aa8292b6d4b6fc8` on 2026-12-06.
31. OpenMBEE Workshop 2027 submission proposal. `docs/outreach/openmbee-2027-proposal.md` in [7], which holds the submitted abstract and the plan of the talk (merged in `https://github.com/zwelz3/weft/pull/83` and revised in `https://github.com/zwelz3/weft/pull/85`, merged as `d68c7f2`, in `https://github.com/zwelz3/weft/pull/91`, merged as `10f44b6`, and in zwelz3/weft#86 (open), which adds this paper).
32. Spike results. `spike/RESULTS.md` in [7] (spike 1 M1 to M6, spike 2 steps 1 to 4, and the F Prime ComCcsds results), with the measurement files in `spike/measurements/`, `spike/holons/BACKENDS.md`, `spike/holons/test_load_holons.py`, and `spike/fprime/`.
33. Toolkit patch series. `toolkit/patches/` and `toolkit/patches/README.md` in [7] (patches `0001` to `0004`).
34. Decision 0011, toolkit patches. `docs/decisions/0011-toolkit-patches.md` in [7].
35. SHACL Advanced Features. W3C Working Group Note, 8 June 2017. `https://www.w3.org/TR/2017/NOTE-shacl-af-20170608/`. The dated URL was read from `https://github.com/w3c/data-shapes` at `bbd8296379a019802b014ccf8d8597089bf8354d`; the note itself was not reachable from the drafting environment.
36. Decision 0012, the metaclass table. `docs/decisions/0012-metaclass-table.md` in [7].
37. Weft open questions. `docs/OPEN-QUESTIONS.md` in [7] (OQ1 to OQ17).
38. Flexo MMS layer 1 service. `https://github.com/Open-MBEE/flexo-mms-layer1-service`. [REF: commit or release to cite; the repository records no review of it.]
39. flexo-mms-sysmlv2. `https://github.com/Open-MBEE/flexo-mms-sysmlv2`, `develop` at commit `6fbd8c424a90307c3fb529c8c270c4839e48cccd` (2026-11-10), including commit `8904367be5cd829f71b9a739fd5dcb55490a3f75`, which seeds the metaclass hierarchy (`src/main/kotlin/org/openmbee/flexo/sysmlv2/MetaclassHierarchy.kt`, `src/main/resources/sysml-metaclasses.ttl`), and `src/main/kotlin/org/openmbee/flexo/sysmlv2/Namespaces.kt`.
40. Decision 0015, the Flexo MMS mirror as an optional extension. `docs/decisions/0015-flexo-mirror-extension.md` in [7], merged in `https://github.com/zwelz3/weft/pull/84` and revised in `https://github.com/zwelz3/weft/pull/87`.
41. Report to the flexo-mms-sysmlv2 maintainers. `docs/outreach/flexo-sysmlv2-rdf.md` in [7], re-verified at [39]'s commit `6fbd8c4` in `https://github.com/zwelz3/weft/pull/87` (merged as `5f12b0650d1462f7f0fc7c8b0a2d162dcbe61121`); decision 0015 [40] records the maintainer's decision to file it.
42. Hydra Core Vocabulary. Hydra W3C Community Group, living document, 4 November 2023. `https://www.hydra-cg.com/spec/latest/core/`. Read from `spec/latest/core/index.html` in `https://github.com/HydraCG/Specifications` at `ee1ee15a4245bf6bc040500502fad4bbb3a22cd6`.
43. Describing Linked Datasets with the VoID Vocabulary. W3C Interest Group Note. [REF: URL and date; not fetched, because the drafting environment does not reach w3.org and no source repository was found.]
44. The TREE hypermedia specification. W3C TREE Community Group, draft (status `w3c/CG-DRAFT`). `https://w3id.org/tree/specification`. Read from `01-tree-specification.bs` in `https://github.com/TREEcg/specification` at `83b943a53277ecd36c936c293406bc354419062a`.
45. ODRL Vocabulary and Expression 2.2. W3C Recommendation, 15 February 2018. `https://www.w3.org/TR/2018/REC-odrl-vocab-20180215/`, which defines the `odrl:purpose` constraint operand. Read from `snapshots/REC-odrl-vocab-20180215/index.html` in `https://github.com/w3c/poe` at `944ab42f8f1440cecaa4f57ebc13018312b00c6b`.
46. OpenMBEE Workshop 2027 call for contributions, read from a saved copy of `https://easychair.org/cfp/openmbee2027` on 2026-12-01, and the workshop website's source, `Open-MBEE/openmbee-workshops.github.io` at commit `a3123dc`, as recorded in [31].
