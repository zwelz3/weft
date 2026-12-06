# How MBSE and RDF technologies combine for spec-driven development and the digital thread

**Author.** [AUTHOR: the maintainer's name, affiliation, and contact address]

**Keywords.** SysML v2; model-based systems engineering; digital thread; RDF; SHACL; PROV-O; AI-assisted development; spec-driven development; Model Context Protocol; F Prime

> First draft of the technical paper that accompanies the abstract submitted to the OpenMBEE Workshop 2027 (OMBEE27) on 2026-12-05. It is a plan until the work it describes ships (AGENTS.md rule 10), and every result is a placeholder until the demonstration and the measurement are run. Repository state is read from `main` at `ea2c52b` on 2026-12-06, with sysml-toolkit 0.13.0 pinned at commit `c8d256b` (decision 0002) and built with the patches `0001` to `0003` in `toolkit/patches/` (decision 0011), holonic `main` pinned at `48e4778` (decision 0003), and specl 1.0.0. That commit holds the submitted abstract and the plan of the talk ([zwelz3/weft#83](https://github.com/zwelz3/weft/pull/83)) and decision 0015 ([zwelz3/weft#84](https://github.com/zwelz3/weft/pull/84)). The structure follows the abstract and the outline in the talk plan's revision on the branch `claude/busy-gauss-gt7wiq-talk-narrative` at `600053b`, which is not merged.

## Abstract

> While spec-driven development usually gives AI coding agents a Markdown specification, an MBSE process already produces a richer specification (requirements decomposed with a verification method each, interface definitions, allocation of function to components, and reviews that approve them). SysML v2 gives that specification a standard route into RDF, because OMG's published schema gives each metaclass an IRI and the SysML v2 API defines a JSON-LD serialization. This talk discusses and demonstrates four outcomes an MBSE process and RDF technologies (RDF, SHACL, and PROV-O) give spec-driven development and the digital thread: verification gaps found by a query over the thread, agent-written requirements checked before a person reviews them, task context that an agent receives only when it is complete, and agent work that traces to the model commit it was built from. Weft, an open-source thought experiment built on sysml-toolkit and holonic, derives an RDF graph from SysML v2 textual notation in git, types each element with OMG's metaclass IRI, and validates project policy over the graph with SHACL, carrying the graph contract of specl (a specification language for agent-driven software development) to SysML v2. Its planned design links the graph to the tests, commits, and instance data around the model and serves it to agents through one MCP service, where holonic assembles and validates what each task requests and records the run in PROV-O. The demonstration replays the pull request to NASA's F Prime flight software framework that added requirement SVC-COMQUEUE-013 with its drop-count telemetry and five unit tests. An agent captures the requirement, the thread shows the verification gap it opens, and a development agent given the service's answer proposes tests, which are compared with the ones F Prime's developers wrote. A measurement compares how completely agents recover F Prime's own requirement-to-test links from the service's answer, from F Prime's Markdown design document, and from the source tree, and the talk reports the result whichever source does best. The talk closes with two conditions a team has to meet before it can trust such a thread: links that survive ordinary edits to the model, and validation that shows its shapes reached the graph.

## 1 Introduction

Spec-driven development gives an AI coding agent a written specification to work from, and in current practice that specification is usually a Markdown document. A Markdown document has only the structure its author writes into it, so an agent reads requirements, interfaces, and verification obligations as prose, and a tool can relate the agent's output to them only by matching strings. specl [17], an open-source specification language at release 1.0.0, gives a Markdown specification stable identifiers, a translation to RDF, and tiered SHACL validation, which makes a software specification queryable and checkable.

An MBSE process already produces a richer specification. Its requirements are decomposed, each with a verification method; its interfaces are defined; function is allocated to components; and reviews approve each of these. SysML v2 gives that specification a textual notation that can be kept in git and reviewed as code. It also gives the specification a standard route into RDF, because OMG's published JSON schema gives each metaclass an IRI [22] and the SysML v2 API defines a JSON-LD serialization [23].

This paper examines four outcomes that an MBSE process and RDF technologies (RDF, SHACL, and PROV-O) give spec-driven development and the digital thread. The four are verification gaps found by a query over the thread, agent-written requirements checked before a person reviews them, task context that an agent receives only when it is complete, and agent work that traces to the model commit it was built from. Each outcome depends on structure that a model holds as data and a Markdown document holds only as prose (verification methods, satisfying components, and links to the artifacts that realize each requirement).

Weft [1] is an open-source thought experiment and working space for combining systems engineering practice with agent-assisted development, licensed under Apache-2.0. It builds on sysml-toolkit [15] for parsing and checking SysML v2 and on holonic [16] for organizing RDF graphs, and it carries specl's graph contract to SysML v2. Weft's package derives an RDF graph from SysML v2 textual notation, types each element with OMG's metaclass IRI, and validates project policy over the graph with SHACL; those parts are built and tested. The design that links the graph to tests, commits, and instance data, and serves it to agents through one Model Context Protocol (MCP) service, is planned. Each statement about Weft in this paper says whether the part it describes is built or planned, and names the requirement in `docs/SPEC.md` [3], the decision record, or the issue that records it.

A team can trust such a thread only after it meets two conditions. The first is that links survive ordinary edits to the model, and the second is that validation shows its shapes reached the graph. Section 6 presents measurements from the repository in which neither condition held by default, and the measures Weft takes for each.

Weft, holonic, and specl have one maintainer, who is the author of this paper, so three of the projects presented here are the author's own.

## 2 Background

### 2.1 Spec-driven development and specl

Spec-driven development is a practice in which an AI coding agent works from a written specification that the project keeps and reviews as an artifact, rather than from instructions given only in a conversation. The specification is the durable statement of what is built, and an agent session that starts later reads the same statement.

specl [17] is an open-source specification language for this practice, released under the MIT license. A specl specification is written in Markdown with stable identifiers (`R1.2`, `US3`), translated to RDF, validated against a tiered SHACL shapes graph, and scored for maturity. specl distinguishes two compatibility surfaces. Semantic versioning covers its API contract (the command line, the entry points, and the Markdown syntax), and its graph contract (the IRIs minted, the triples emitted, and each property's range) is treated as a data migration for every user when it changes [18].

Weft's own build plan, `docs/SPEC.md`, is a specl specification. It holds 52 requirements, each with acceptance criteria, an implementation status, and the tests that verify it, and CI translates and validates it. At the commit read, 13 requirements are verified, 1 is implemented, 1 is in progress, and 37 are not started.

### 2.2 SysML v2 textual notation and its route into RDF

SysML v2 defines a textual notation for models alongside its graphical notation. A model in textual notation is a set of text files that diff line by line, so git hosting and pull requests give the model review and approval without additional infrastructure ([decision 0001](../decisions/0001-git-is-the-record.md)).

OMG publishes a JSON schema for SysML v2 whose definitions cover every KerML and SysML metaclass. At revision 20250201, each metaclass's `$id` is an IRI of the form `https://www.omg.org/spec/SysML/20250201/<Metaclass>` [22]. The SysML v2 API's JSON-LD contexts map the keys of the API's JSON to terms; OQ16 in `docs/OPEN-QUESTIONS.md` [8] records, for example, that they map `value` to one term, typed as a reference for `FeatureValue` and as a literal for the literal metaclasses [23]. An element of a SysML v2 model therefore has a standard class IRI and a standard JSON representation, from which an RDF node follows. Weft reads the JSON that sysml-toolkit writes and types elements with the schema's IRIs; it does not read the API's JSON-LD, so no Weft test covers the JSON-LD route.

sysml-toolkit [15] is a Rust implementation of SysML v2 and KerML in the Open-MBEE organization, licensed under Apache-2.0, with a `sysmlv2` command-line tool and Python bindings. It parses textual notation with error recovery, resolves names against a vendored standard library that carries the normative element identifiers, writes and reads SysML v2 API JSON, implements the specification's validation constraints and a separate lint layer, and provides a transformation API that edits text without disturbing its formatting ([decision 0002](../decisions/0002-sysml-toolkit-for-parsing-and-checking.md)). The toolkit derives each user element's identifier from its owner's identifier and a segment, which is the element's name or, when it has no name or its name is taken, its position; a document's root identifier derives from the source name the toolkit is given ([toolkit identity plan](../plans/toolkit-identity-patch.md)). Section 6.1 returns to the consequences of that derivation.

OMG publishes the JSON schema under terms that do not allow reposting it, and sysml-toolkit pins it by SHA-256 and downloads it rather than carrying it. Weft's package ships a table generated from the schema that holds metaclass names, their `$id` IRIs, and the range of each reference-valued property, 175 metaclasses and 10,032 (metaclass, property) pairs in all, and no schema text ([decision 0012](../decisions/0012-metaclass-table.md)). A derivation therefore needs no network access and no schema file.

### 2.3 RDF, SHACL, PROV-O, and OSLC links

RDF represents data as triples of a subject, a predicate, and an object, in which subjects and predicates are IRIs [26]. A named graph is a set of triples identified by an IRI, and a dataset holds several named graphs that a query can address separately.

SHACL validates an RDF graph against shapes [27]. A shape selects its focus nodes through a target (a class, a named node, or, under SHACL Advanced Features, a SPARQL query) and states constraints on them with a severity of Violation, Warning, or Info. A validation report holds one result for each constraint a focus node fails, and core SHACL reports a graph as conforming exactly when the report holds no result. A shape whose target selects no node produces no result, so a graph that a shape never reached conforms to it.

PROV-O is the W3C ontology for provenance [28]. It describes activities, the entities they use and generate, and the agents associated with them, and a qualified association (`prov:qualifiedAssociation`) can name the plan an agent followed (`prov:hadPlan`).

The OSLC requirements management vocabulary [30] defines link properties between a requirement and the artifacts around it, among them `oslc_rm:trackedBy`, `oslc_rm:implementedBy`, and `oslc_rm:validatedBy`.

### 2.4 holonic

holonic [16] is an open-source Python library, released under the MIT license, that organizes an RDF dataset into holons ([decision 0003](../decisions/0003-holonic-for-graph-organization.md)). A holon is an IRI with four kinds of named graph. Interior graphs hold data, boundary graphs hold SHACL shapes and portal definitions, projection graphs hold what other holons see, and context graphs hold membership and provenance. Portals move data between holons through SPARQL CONSTRUCT queries; a `cga:TransformPortal` carries a query, a `cga:IconPortal` declares a relationship for navigation without carrying data, and a `cga:SealedPortal` declares a relationship whose traversal is blocked. Membrane validation validates the union of a holon's interior graphs against its boundary shapes. A traversal given an agent IRI is recorded as a PROV-O activity, and a traversal of a portal template, whose target is bound per call, records the template as the activity's plan ([decision 0010](../decisions/0010-model-holon.md), behaviors 5 and 14). holonic runs on an in-memory rdflib backend and on Apache Jena Fuseki.

holonic 0.8.0 is on PyPI. The enhancements Weft's design requires are merged to holonic's `main` and not yet released, so Weft pins `main` at commit `48e4778` until holonic 0.9.0 is published.

### 2.5 The Model Context Protocol

The Model Context Protocol (MCP) [29] is an open protocol through which an agent runtime calls the tools a server offers. An MCP server can run as a local process that communicates over standard input and output, which needs no network server. The MCP Python SDK is released under the MIT license ([MCP service plan](../plans/mcp-service.md)).

## 3 Approach

### 3.1 The derivation the four outcomes share

The four outcomes rest on one derivation, which is built. `weft.toolkit.full_json` passes each model file to sysml-toolkit's Python bindings under its path relative to the project root, and refuses sources in which the toolkit's check reports an unresolved reference. `weft.normative` maps each element of the toolkit's JSON to one RDF node typed with its metaclass's schema `$id` (R2.1). It decides each reference-valued property's range from the schema table before emitting it, emits every reference as an IRI, and fails on a property whose range it cannot decide (R2.2). Elements are minted under the base that the project's `weft.toml` configures, an element owned by a library package under that package's base, a requirement or concern from its declared short name, and a standard-library element under OMG's identifier as a `urn:uuid:` IRI (R2.3, R2.6; [decision 0009](../decisions/0009-iri-bases.md), [decision 0014](../decisions/0014-library-package-element-bases.md)). On the pump-system model in the package's tests, the derivation turns 663 elements into 15,649 triples with no failure ([graph contract](../graph-contract.md), version 0.4.0).

The profile package `WeftProfile` ships inside the `weft` package with seven SHACL shapes for its rules (R4.1, R4.6; [profile](../profile.md)). Its trace metadata, `TraceLinks`, holds keys of the form `kind:identifier`, such as a test identifier, which the derivation resolves through the project's configuration to IRIs and emits under the OSLC link properties as object properties (R4.2, [decision 0013](../decisions/0013-trace-metadata.md)). The projection, the adapters, the version and model holons, the intents, the reports, and the MCP service are planned, and Table 1 lists each part of each outcome with the open-source project that delivers it.

**Table 1.** The four outcomes, the open-source project that delivers each part, and the part Weft adds. "Built" means merged to `main` with the tests its requirement names; "planned" means stated in a requirement or decision record and not built.

| Outcome | sysml-toolkit | holonic | MCP | Weft's addition | State |
|---|---|---|---|---|---|
| Verification gaps found by a query over the thread | Parsing, JSON interchange | Holons, portals, named-graph organization | | Derivation (R2), trace links (R4.2), projection (R3.1), dictionary and test inventory adapters (R5.1, R5.2), gap analysis (R8.2) | Derivation and trace links built; projection, adapters, and gap analysis planned ([zwelz3/weft#37](https://github.com/zwelz3/weft/issues/37), [#38](https://github.com/zwelz3/weft/issues/38), [#41](https://github.com/zwelz3/weft/issues/41)) |
| Agent-written requirements checked before a person reviews them | Metamodel well-formedness checks, lint, transformations | Membrane validation | Tool calls from the agent | Policy shapes (R4.6), capture tools (R9.1), `validate` (R9.2) | Shapes built; tools planned ([#42](https://github.com/zwelz3/weft/issues/42), [#43](https://github.com/zwelz3/weft/issues/43)) |
| Task context that an agent receives only when it is complete | | Portal templates, ephemeral working holons, membrane validation | Tool calls from the agent | Model holon (R6.2), intents (R7.1 to R7.8), `list_intents` and `run_intent` (R9.3) | Planned ([#39](https://github.com/zwelz3/weft/issues/39), [#40](https://github.com/zwelz3/weft/issues/40), [#43](https://github.com/zwelz3/weft/issues/43)) |
| Agent work that traces to the model commit it was built from | | PROV-O records of each traversal | Client name reported by the agent | Version holons per recorded ref with the resolved commit (R6.1), the provenance record of a run (R7.1) | Planned ([#39](https://github.com/zwelz3/weft/issues/39), [#40](https://github.com/zwelz3/weft/issues/40)) |

**Figure 1.** [FIGURE 1: Architecture. SysML v2 text in git passes through sysml-toolkit to Weft's normative graph and profile shapes, which holonic organizes into version, source, model, and working holons behind one MCP service with capture and serve tools; built parts are shaded and planned parts outlined.]

### 3.2 Design commitments

Weft's working rules in `AGENTS.md` [1] carry specl's rules on graph contracts and identity to SysML v2 and add rules that follow from keeping a model in git. Table 2 lists the commitments that bear on a reader who adopts the graph or the model, with the evidence the repository holds for each.

**Table 2.** Design commitments and their evidence.

| Commitment | Statement | Evidence |
|---|---|---|
| Git is the record | SysML v2 textual notation in git is authoritative. Flexo MMS is an optional one-way mirror at tier 1, and every core feature works on a git checkout without a server | [Decision 0001](../decisions/0001-git-is-the-record.md); [decision 0015](../decisions/0015-flexo-mirror-extension.md) builds the mirror as an extension outside Weft's package |
| Reasons are records, and prompts are not | A prompt that produces or edits the model is not kept. The reasons behind a modeling choice go into a decision record linked to the elements it concerns | AGENTS.md rule 2; the profile's `decidedBy` trace feature resolves a key to a decision record's IRI ([decision 0013](../decisions/0013-trace-metadata.md)) |
| The graph contract is a migration surface | The IRIs minted, the triples emitted, and each property's range are a data migration for every user when they change, whatever the package version | AGENTS.md rule 3; `docs/graph-contract.md` carries its own version (0.4.0) and lists the changes of each version; a toolkit patch that changes the emitted triples is recorded there by the pull request that adds it ([decision 0011](../decisions/0011-toolkit-patches.md)) |
| IRIs are minted only into namespaces their owner controls | A project's elements are minted under the project's base and a library's under the library's base. Weft has no default base | AGENTS.md rule 4; decisions 0009 and 0014; R2.3's test that a project without a configured base fails and mints nothing |
| Object properties are never emitted as literals | A property's range is decided before it is emitted | AGENTS.md rule 5; R2.2's tests that no reference-valued property is emitted as a literal |
| No network access at validation time | Shapes, vocabularies, and libraries resolve from the installed package or the checkout | AGENTS.md rule 9; the metaclass table and the profile ship in the package (decisions 0012 and 0013). The test suite run with the network disabled (R1.5, [zwelz3/weft#47](https://github.com/zwelz3/weft/issues/47)) is not started |
| Metamodel well-formedness belongs to the toolkit | Weft runs sysml-toolkit's checks and does not restate the specification's constraints in SHACL; Weft's SHACL covers project policy, profile rules, and instance data | AGENTS.md rule 6; decision 0002 |

The commitments constrain what Weft claims as its own. sysml-toolkit implements well-formedness, holonic implements holons, portals, membranes, and provenance recording, and MCP defines the tool calls, so the parts in the "Weft's addition" column of Table 1 are the only parts this paper presents as Weft's contribution.

### 3.3 Verification gaps found by a query over the thread

A verification gap is a requirement that declares how it is verified and has no evidence that it is. Finding one takes links across the model and the artifacts outside it, because the requirement and its verification method are in the model while the tests and the telemetry that verify it are in the source tree and the generated dictionary. In a Markdown design document such a link is an identifier in prose or in a table, which a tool recovers by string matching; specl's graph contract replaces that for software specifications, and Weft carries it to SysML v2. In Weft's graph each link is an object property whose object is an IRI, so a gap is the absence of a triple that a SPARQL query can detect.

The built part of this outcome is the trace link. A `TraceLinks` metadata usage on a requirement with `validatedBy = "test:..."` derives one `oslc_rm:validatedBy` triple from the requirement to the test's IRI, and no trace property is emitted as a literal (R4.2). The planned parts are the projection that restates the normative graph in the thread's terms (R3.1), the adapters that turn F Prime's dictionary and test inventory into source holons (R5.1, R5.2), the gap analysis (R8.2), and one version holon per recorded ref, so that the gap a change opens is the difference between two refs (R6.1).

Spike code has run the gap analysis on the F Prime stand-in that Section 4 describes, under a spike namespace and outside the package (`spike/fprime/matrix.py`, [13]). On that model the unverified-requirements query returned all 20 requirements, because the model holds no verification case, and 9 of the 31 ComQueue unit tests reached a requirement, 5 of them through a `REQUIREMENT("SVC-COMQUEUE-013")` tag and 4 through the commit that added the test with a requirement row. Only SVC-COMQUEUE-013 has tests tagged with its identifier, and F Prime tags tests selectively, so these counts describe what a tag-based trace recovers from F Prime's history and not a defect in F Prime.

What the thread adds over the tags is the context of a gap. The planned gap query returns, for each requirement and ref, the requirement's verification method, the component that satisfies it, the dictionary rows that component defines, and the tests that trace to it ([zwelz3/weft#41](https://github.com/zwelz3/weft/issues/41), `queries/`). On the ref that captures SVC-COMQUEUE-013, the model declares the requirement's verification method `test` and its satisfying component `ComCcsds::comQueue`, and the test inventory paired with that ref holds no test tagged with it, so the query is designed to return the requirement with its four drop-count channels and no traced test.

### 3.4 Agent-written requirements checked before a person reviews them

An agent that writes SysML v2 needs a check it can run before a person reads its draft, so that the review starts from text that is well-formed and complete by the project's rules. Two checks apply, and each belongs to a different project. sysml-toolkit's check enforces the metamodel's well-formedness constraints, and Weft's policy shapes enforce what the thread needs from a well-formed model (AGENTS.md rule 6).

The policy shapes are built (R4.6). At Violation severity, a requirement usage that a `satisfy` claim, a verification objective, a derivation connection, a refinement or trace dependency, or trace metadata links to must have a declared short name, because without one the link would point at an identifier derived from the model's structure and names, which a rename changes ([decision 0008](../decisions/0008-requirement-stereotype.md)). At Warning severity, every thread requirement must have a declared short name, a verification method, and a verification case whose objective verifies it. A requirement written without a verification method passes sysml-toolkit's checks and draws the Warning, which is the finding that step 4 of the demonstration shows.

A Violation-severity shape that the primary authoring path cannot satisfy fails every model that contains one of its focus nodes, whatever the author writes, and specl met that defect when a Violation-severity shape that no Markdown-authored decision could satisfy survived two releases [18]. Weft therefore requires every property that a Violation-severity shape requires to be producible from SysML textual notation, and a test asserts it on the corpus model in `models/profile-corpus/` (AGENTS.md rule 7, R4.5).

The capture tools that expose these checks to an agent are planned. The MCP service offers `check`, `lint`, `describe_element`, `list_members`, `apply_transformation`, and `render_view` over sysml-toolkit (R9.1, [zwelz3/weft#42](https://github.com/zwelz3/weft/issues/42)), and `validate`, which runs the policy shapes over a version holon derived from the working tree (R9.2, [zwelz3/weft#43](https://github.com/zwelz3/weft/issues/43)). The capture tools write only inside the checkout the service was started in, and the service does not commit, push, or open pull requests (R9.4). The review gate is the pull request that carries the agent's change, where a person reads the diff (decision 0001), and the prompt that produced the change is not kept (AGENTS.md rule 2). The approval is recorded by the git host and not in the thread. A graphical edit made in an editor that writes textual notation to a folder that git commits reaches the same checks and the same review (Section 6.1). Whether the toolkit's Python bindings expose its transformation API at the pinned commit is unverified ([MCP service plan](../plans/mcp-service.md)).

### 3.5 Task context that an agent receives only when it is complete

An agent connected to an open query endpoint, such as an MCP wrapper around a SPARQL endpoint or the SysML v2 API, receives whatever its queries return. Nothing in that arrangement tests whether the agent holds what its task needs before it starts. Following every trace link from the model collects what is reachable rather than what the task needs, and it states no point at which the collection is complete. Hydra, VoID, and TREE describe how to fetch linked data, and ODRL's purpose constraints govern access by stated purpose, and none of them states what a process requires (decision 0010).

Decision 0010 states that requirement as an intent. An intent is a SHACL shape graph of what a consumer must hold to carry out one process, kept in git with one CONSTRUCT query per input. One model holon per project describes the model, reaches each recorded ref's version holon and each source holon through icon portals, and offers each intent's inputs as portal templates in its boundary. A run creates an ephemeral working holon, registers a copy of the intent's shape graph as its boundary, traverses each input's template into it, and validates its membrane, and a conforming membrane means the collection is complete for that intent. The service's `run_intent` returns the working holon's content, its validation report, and the run's provenance, and returns no content when the report holds a Violation (R9.3). A source-holon input that the project configuration closes stays offered and is suspended with `cga:isTraversable false`, so holonic's `traverse_template` refuses it and the run ends with a denial report that names the closed input (R7.7, R7.8).

The verification task intent for a requirement holds the requirement, its verification method, the component that satisfies it, the dictionary rows that component defines, and the component's existing tests (R7.3, [intent examples](../plans/intent-examples.md)). It serves an agent that writes tests for a requirement with none traced to it, which is the task step 6 of the demonstration gives the development agent.

Every part of this outcome that is Weft's is planned (R6.2, R7.1 to R7.8, [zwelz3/weft#39](https://github.com/zwelz3/weft/issues/39), [#40](https://github.com/zwelz3/weft/issues/40)). The holonic parts it uses are merged at the pinned commit, and a probe recorded in decision 0010 exercises them there (portal templates bound per call, refusal of a suspended template, and removal of templates with the holon that offers them). At tier 0 an intent directs an agent and does not control it, because a reader of the checkout can open any source directly. In the demonstration and the measurement the development agent's only tool is the service. Enforcement requires a service between the consumer and the source, which is a tier 1 addition, and a research spike precedes any decision on it ([intent enforcement spike](../plans/intent-enforcement-spike.md)).

### 3.6 Agent work that traces to the model commit it was built from

A reviewer judges a test an agent proposes against the specification state the agent read. A ref names a state only until it moves, so Weft's design records the commit. Each recorded ref has a version holon whose context records the commit the ref resolved to at derivation, and every run of an intent copies that commit into its provenance (decision 0010). holonic records each traversal of a run as a PROV-O activity associated with the agent and with the template as its plan, when the traversal is given an agent IRI. A proposed test is therefore traced from the run that produced it to the agent, the commit, and the requirement as stated at that commit. Baselines are git tags, the project configuration records each baseline tag's commit, and the derivation fails when a tag resolves to another commit (R6.4).

This outcome is planned (R6.1, R7.1). The proposal [2] has the service identify the agent by the name its MCP client reports, so the identity is self-reported, and authenticating it is a tier 1 question. holonic mints the provenance activities' IRIs under `urn:prov:traversal:` and `urn:prov:association:`, namespaces Weft does not control, so those IRIs stay outside Weft's graph contract and no thread link points at them (AGENTS.md rule 4).

## 4 Demonstration

### 4.1 Source data

F Prime is NASA's open-source flight software framework, distributed under the Apache License 2.0 [24]. Weft's public stand-in data under `data/fprime-comccsds/` is taken from F Prime at commit `433db6e` [25]. It covers the `ComCcsds` communications subtopology and its `Svc::ComQueue` component, with requirements SVC-COMCCSDS-001 to 007 and SVC-COMQUEUE-001 to 013 with their text and verification method, 35 dictionary rows generated with `fpp-to-dict`, an inventory of the 31 ComQueue unit tests of which 5 carry a requirement tag, and five commits with the requirement rows and the tests each one added. Every file under `source/` is an unmodified copy from that commit, and `generate.py` derives the tables from a checkout of it.

F Prime publishes no SysML, so the stand-in model in `models/fprime-comccsds/` restates in SysML v2 the structure that F Prime's FPP files hold ([zwelz3/weft#57](https://github.com/zwelz3/weft/pull/57)). Its four files hold 425 lines, 20 requirements, 23 `satisfy` claims, 11 component instances, 5 topologies, and 37 definitions, and `sysmlv2 check --strict` passes on it with no finding. In a project that starts from SysML the model precedes the FPP, which is the reverse of the order here. The model imports the stand-in profile in `spike/model/profile.sysml` and not the packaged `WeftProfile`, and the package's derivation runs on it once [zwelz3/weft#58](https://github.com/zwelz3/weft/issues/58) adds its configuration.

The change the demonstration replays is F Prime commit `fa2fe56` (pull request 6174). It added SVC-COMQUEUE-013 ("`Svc::ComQueue` shall report cumulative, per-port message drops caused by async ingress and managed queue overflow separately, including both overflow policies and disabled queues"), four drop-count telemetry channels (`comIngressDropped`, `buffIngressDropped`, `comManagedDropped`, `buffManagedDropped`), and five unit tests tagged with the requirement (`OffNominal.BufferAsyncIngressDrop`, `OffNominal.ComPacketAsyncIngressDrop`, `OffNominal.ConcurrentComAsyncIngressDrop`, `OffNominal.FifoDropNewestAccounting`, `OffNominal.FifoDropOldestAccounting`). The stand-in model is committed in two steps, a base ref without SVC-COMQUEUE-013 (`659059a`) and a capture that adds the requirement, its `satisfy` claim, and the four channels (`59fe8e9`), so a live capture recreates a change with a known answer.

The stand-in is extracted after pull request 6174, so its dictionary and test inventory already hold the change. The demonstration pairs the base ref with a dictionary and a test inventory extracted at `fa2fe56`'s parent, and the captured ref with the dictionary at `fa2fe56` and the test inventory at its parent. In F Prime the channels and the tests landed in one commit, so the second pairing is constructed; it models the state in which a requirement and its telemetry are designed and its tests are not yet written. F Prime's five tests are held out of every input the development agent receives.

### 4.2 Procedure

Table 3 lists the steps and the component that delivers each. The Weft steps (checks, derivation, gap queries, intent runs, validation) make no network request. The language model is remote, so the demonstration as a whole needs a network connection, and each agent step has a recorded fallback because a language model's output varies between runs.

**Table 3.** Demonstration steps, after the plan in the proposal [2].

| Step | What is shown | Component that delivers it | State |
|---|---|---|---|
| 1 | The requirement text, the four telemetry rows, and the five tests from pull request 6174 | Context | Data in the repository |
| 2 | The thread on the base ref, with each ComQueue requirement, its verification method, its satisfying component, its dictionary rows, and its traced tests | Weft derivation, adapters, and gap query | Derivation built; adapters and gap query planned |
| 3 | A capture agent connected to the MCP service adds SVC-COMQUEUE-013 with its documentation, subject, and rationale, its `satisfy` claim, and the four channels, without a verification method; the screen shows the toolkit's findings and the agent's corrections | sysml-toolkit through Weft's capture tools | Planned |
| 4 | `validate` reports at Warning severity that the new requirement has no verification method and no verification case, which the toolkit's checks accept; the agent adds the `test` method, and the pull request diff touches only the added elements | Weft policy shapes in a holonic membrane | Shapes built; `validate` planned |
| 5 | The gap query on the captured ref shows SVC-COMQUEUE-013 with the method `test` and no traced test, and the comparison with the base ref shows the requirement is new | Weft version holons per ref | Planned |
| 6 | A development agent whose only tool is the service calls `list_intents` and the verification task intent for SVC-COMQUEUE-013, and receives the requirement, its satisfying component, the four channels, and ComQueue's existing tests | Weft intent and serve tools on holonic | Planned |
| 7 | With the dictionary source removed, the same call fails membrane validation, which names the missing telemetry property, and the service returns no content | holonic membrane on Weft's intent shape | Planned |
| 8 | The development agent proposes test cases, shown beside the five tests F Prime's developers wrote; a proposed test is traced back to the run's provenance record and to the requirement at the commit read | Weft and holonic provenance | Planned |
| 9 | The measurement of Section 5 | The measurement | Planned |

**Figure 2.** [FIGURE 2: The thread for SVC-COMQUEUE-013 on the base ref and on the captured ref, with the requirement, its verification method, its satisfying component, its four dictionary rows, and the absent test link that is the gap; pending work items 2 to 4 of the proposal.]

**Figure 3.** [FIGURE 3: One run of the verification task intent, showing the working holon, the three portals the run crossed, the membrane report, and the provenance record that links a proposed test to the agent and the commit read; pending work items 8 to 10 of the proposal.]

Step 8 shows proposed test cases (each a name and the assertion it makes) rather than compiled tests, because building F Prime's unit tests adds a toolchain the demonstration does not otherwise need. Whether the proposals cover the behaviors of F Prime's five tests (async ingress drops for each buffer type, concurrent drops, and drop accounting under both overflow policies) is judged by inspection, and the measurement carries the quantitative claim. [RESULT: proposed test cases compared with F Prime's five tests, pending step 8 and work items 8 to 10.]

The proposal [2] orders the work as a ladder, so that each level shows Weft's own contribution if the levels above it are not ready (Table 4).

**Table 4.** Fallback levels of the demonstration.

| Level | Steps | Measurement arm A | Work required |
|---|---|---|---|
| Full | 1 to 9 | The intent's result | All work items |
| Without serve | 1 to 5, and 8 with the agent given the gap query's output and `describe_element`, and 9 | The gap query's output for each requirement | Items 1 to 7 and 11 |
| Floor | 1, 2, and 5 on refs committed by hand, with capture shown as a recording | None; the measurement is described as planned | Items 1 to 4 |

### 4.3 Reproducing the demonstration

The repository is public under Apache-2.0, and the parts that exist reproduce from a checkout. `pixi run -e dev first` in a clone of zwelz3/weft builds the sysml-toolkit bindings from the pinned commit with the patch series applied, then runs the lint checks, the tests, the validation of `docs/SPEC.md`, and the documentation build (`CONTRIBUTING.md`). The model check at either model commit is `sysmlv2 check --strict --lib <sysml.library dir> spike/model/profile.sysml models/fprime-comccsds/*.sysml`. `python spike/fprime/run.py <sysmlv2 binary> <sysml.library dir> <toolkit checkout> <out-dir>` reruns the spike's model check, conversions, derived-shape validation, holon traversal, and traceability matrix on the stand-in, with the toolkit checkout holding OMG's two JSON schemas, which the toolkit's `tools/fetch-spec-refs` downloads [13]. `python generate.py fprime`, run in `data/fprime-comccsds/` with `fprime` the path of a checkout of F Prime at `433db6e` and with `fprime-fpp` 4.0.0a2 installed, regenerates the stand-in's tables [25]. [PLACEHOLDER: the single command that runs the demonstration's deterministic steps on a checkout, pending work items 2 to 10.]

The stand-in is derived from F Prime under the Apache License 2.0, and F Prime's license and notice files are copied unchanged in `data/fprime-comccsds/source/`. F Prime's notice restricts use of the names Caltech and the Jet Propulsion Laboratory to endorse derived products, and neither Weft nor this paper states an endorsement.

## 5 Evaluation

### 5.1 Design of the measurement

The measurement asks how completely an agent recovers F Prime's own requirement-to-test links from three sources. It was fixed in the proposal [2] before any run, and its result is reported whichever source does best. Table 5 states it.

**Table 5.** Design of the measurement.

| Item | Value |
|---|---|
| Task | For each ComQueue requirement, list the unit tests that verify it, from the 31 ComQueue unit tests |
| Test source | `Svc/ComQueue/test/ut/ComQueueTestMain.cpp` and `Svc/ComQueue/test/ut/ComQueueTester.cpp` at F Prime commit `433db6e`, with every `REQUIREMENT(...)` tag and the five `COMMENT(...)` lines in `ComQueueTestMain.cpp` removed |
| Ground truth | 9 links from the commits that add one requirement row together with tests: SVC-COMQUEUE-011 to 2 tests (`064fe29`, pull request 4559), SVC-COMQUEUE-012 to 2 tests (`f70926c`, pull request 5884), and SVC-COMQUEUE-013 to its 5 tagged tests (`fa2fe56`, pull request 6174) |
| Arm A | The agent's only tool is the MCP service, and it receives the verification task intent's result for each requirement |
| Arm B | The agent receives F Prime's Markdown design document for ComQueue (`Svc/ComQueue/docs/sdd.md`, which holds the requirements table) and the test source |
| Arm C | The agent receives `data/fprime-comccsds/` and the test source with file search, excluding the `trace/` tables, the dataset's README, the design document, and the unstripped test directory |
| Controls | The same language model, agent runtime, and prompt in every arm, and a number of runs per arm stated before the first run. Every arm receives the stripped test source, and in arm A the thread is derived from it |
| Metrics | Recall of the 9 links; links proposed for SVC-COMQUEUE-011 to 013 that are outside the ground truth, reviewed by hand and reported as confirmed or unconfirmed; context consumed; tool calls |

[PARAMETER: the language model, the agent runtime, the prompt, and the number of runs per arm, fixed before the first run.]

Recall is the primary metric because the ground truth is partial. A test outside it can verify one of the three requirements without having been added in the same commit, so a proposed link outside the ground truth is not scored as an error until it is reviewed. The other ten ComQueue requirements are excluded from scoring because F Prime's history gives none of them a link per requirement. Commit `bba7669` (pull request 1741) added SVC-COMQUEUE-001 to 009 together with the five tests of the original test file as one block, and `c3b2e04` (pull request 3546) added SVC-COMQUEUE-010 without a test.

The five `COMMENT(...)` lines are the only such lines in the test source, and each states the behavior one of the five SVC-COMQUEUE-013 tests checks. They are stripped with the tags, so no arm can recover links from them. Test names are kept, because they are F Prime's code, so every arm sees them and they are part of the signal each arm can use. Names such as `ComPacketAsyncIngressDrop` and `DepthZeroQueue` restate terms of SVC-COMQUEUE-013 and SVC-COMQUEUE-012.

### 5.2 Results

**Table 6.** Results of the measurement.

| Arm | Recall of the 9 links | Links outside the ground truth (confirmed, unconfirmed) | Context consumed | Tool calls |
|---|---|---|---|---|
| A, the service's answer | [RESULT: arm A, pending work item 11] | [RESULT] | [RESULT] | [RESULT] |
| B, the Markdown design document | [RESULT: arm B, pending work item 11] | [RESULT] | [RESULT] | [RESULT] |
| C, the source tree | [RESULT: arm C, pending work item 11] | [RESULT] | [RESULT] | [RESULT] |

[RESULT: which arm recovers the most links, and by how much across runs, pending work item 11. The paper reports this result whichever arm does best, including a result in which arm A does not outperform arm B.]

### 5.3 Threats to validity

The measurement covers one component of one framework, with a ground truth of 9 links across 3 requirements, so its result is a single case and does not generalize to other components without a further measurement. Test names that restate requirement terms give every arm a lexical signal, so a high recall in every arm is consistent with the names, and not the source each arm receives, carrying the links. Arm A's input is derived from the stripped source, so the intent's result carries no link that the tags or the comments would have supplied. Agent output varies between runs, which is why the number of runs per arm is fixed before the first run.

## 6 Conditions for trusting the thread

### 6.1 Links that survive ordinary edits to the model

A thread link is a triple whose object is an element's IRI. When an ordinary edit changes an element's IRI, a link held outside the model (in an issue, a test report, a decision record, or a mirror) points at nothing or at another element, and validating the model does not report it, because the model after the edit is well-formed. While the toolkit's derived identifiers serve its own purposes (deterministic reconstruction, compact deltas, and payloads with explicit identifiers), they change under ordinary edits, and Weft's first spike measured how ([13], M1, toolkit 0.10.2). Table 7 gives the measurement.

**Table 7.** Identifier churn under seven edits to the 507-element pump model, sysml-toolkit 0.10.2 (`spike/RESULTS.md`, M1). An identifier is changed when it is absent after the edit and reassigned when it survives and denotes another element.

| Edit | Edited identifiers changed, reassigned | Untouched identifiers changed, reassigned |
|---|---|---|
| Rename a part definition | 29 of 29, 0 | 0 of 478, 0 |
| Insert a part and a part definition where no positional element follows | none edited | 0 of 507, 0 |
| Insert a part and a part definition above the six `satisfy` usages | none edited | 122 of 507, 4 |
| Move a requirement to another package | 7 of 10, 3 | 122 of 497, 4 |
| Move an interface between two part definitions in one package | 5 of 5, 0 | 0 of 502, 0 |
| Reorder two parts | 0 of 8, 0 | 0 of 499, 0 |
| Extract a definition with the toolkit's refactoring | 4 of 8, 0 | 121 of 503, 5 |

Two patterns account for every changed or reassigned untouched identifier. An edit confined to named elements changes only the edited subtree. An edit that adds or removes a member above the model's six `satisfy` usages in their package changes every identifier in those usages' subtrees and hands surviving identifiers to different `satisfy` usages. Each `satisfy` usage would take the name of the requirement it references, which that requirement already holds in the package, so the usage takes a positional segment instead. A second measurement (M2) showed that a document's identifiers derive from the source name the toolkit is given, so one project converted from two checkout locations with absolute paths shared no identifier.

Weft responds at three levels, two built and one planned. First, the elements the thread links to are identified by what an author writes rather than by derived identifiers. A trace link's object is an issue, a commit, a test, or a decision record, identified by a key that the project's configuration resolves to an IRI, so the object depends on no toolkit identifier (decision 0013, built). Its subject is the annotated element's IRI, which the graph contract mints from a declared short name only for a requirement or a concern and from the toolkit's identifier for every other element. A requirement's IRI is minted from its declared short name, which a rename of the declared name or a move to another package leaves unchanged, and the Violation-severity shape of Section 3.4 makes that rule total for every requirement the thread links to (decision 0008, built). Decision 0008 identifies a `satisfy` claim by the IRIs of its requirement and its satisfying element rather than by the claim's identifier. The projection that will apply that rule is planned (R3.1), and the projection section of the graph contract, which is still spike 1's, mints claims from the toolkit's identifier. Second, the derivation passes the toolkit each file's path relative to the project root with `/` separators and reads each file with LF line ends, and a test asserts that one project checked out at two paths derives isomorphic graphs (R2.4, built).

Third, the remaining elements need identifiers that follow the source text through edits, which takes a change to the toolkit's Rust crates and its Python bindings (decision 0011). `IDS.md` in sysml-toolkit lists stable identity across renames as backlog, deferred pending an identity-lifecycle design. Weft carries its changes to the toolkit as a `git format-patch` series in `toolkit/patches/`, applied to the pinned commit before the bindings are built and written as upstream contributions (decision 0011, [14]). The identity design separates an element's identifier from its derivation key, pairs elements across an edit by the start of each declaration and the element's metaclass, persists only the identifiers that diverge from the derivation in a sidecar, and rebases identifiers across an edit made outside the toolkit by diffing the text ([toolkit identity plan](../plans/toolkit-identity-patch.md), R11.1 to R11.3). No identity patch is written yet ([zwelz3/weft#45](https://github.com/zwelz3/weft/issues/45)), and the series is not submitted upstream until the maintainer decides to.

The three patches in the series at the commit read concern a narrower form of the same condition, in which a link is lost by an edit that changes only the form of the text. A dependency's body was parsed and discarded at the pinned commit, so metadata such as `@Trace;` written in the body was absent from the graph without a finding ([zwelz3/weft#72](https://github.com/zwelz3/weft/issues/72)). Patches `0001` and `0002` add a failing test and the fix, and a test now asserts that a dependency annotated in prefix form and the same dependency annotated in its body derive the same graph (R4.1). Patch `0003` records, as a failing test, that the toolkit builds a list of three or more items as one flat expression whose derived `argument` holds only two items ([zwelz3/weft#62](https://github.com/zwelz3/weft/issues/62)); the derivation reads trace keys from the list's parameter memberships instead, so adding a third key to a list loses none, and the fix patch is open work.

An edit made in a graphical editor is also an ordinary edit. In a round trip through a commercial browser-based SysML v2 editor, four diagram edits (add a part, rename a part definition, move a part definition to another package, add a `satisfy` claim) were written to a linked folder (a browser file-system directory standing in for a folder on disk) and committed with git. Each edit rewrote only the edited element and the references to it, every state passed `sysmlv2 check --strict`, and every declared short name, metadata usage, and comment survived; the rename and the move replaced the identifiers of the edited element and its owned elements, so the short name and not the identifier carried identity through those edits (OQ11, [8]).

[RESULT: identifier churn under the seven M1 edits re-measured on sysml-toolkit 0.13.0 with the patch series applied, and with the identity changes once they exist, pending work item 12 and zwelz3/weft#45.]

### 6.2 Validation that shows its shapes reached the graph

A SHACL report that holds no result says that no focus node failed a constraint. It does not say that any shape selected a focus node, so a graph that no shape reached passes with the same report as a graph that every shape checked. Weft's spikes met this case first in spike 1. There the shapes derived from the model's definitions targeted the exported class IRIs, while the normative graph is typed with the toolkit's metaclass IRIs, so the shapes validated that graph vacuously. holonic resolved the case in [zwelz3/holonic#54](https://github.com/zwelz3/holonic/pull/54), and membrane validation now reports each typed interior node that no boundary shape targets, at Info by default and at Violation when the boundary declares `cga:untargetedTypeSeverity sh:Violation` or a traversal is run with `fail_on_breach` (OQ6, [8]). On spike 1's graph that report listed all 507 typed nodes as untargeted. Spike 2 repeated the run on its 630-element graph on the rdflib and Fuseki backends; with `cga:untargetedTypeSeverity sh:Violation` declared, the membrane reported `conforms = True` and health compromised, so the conformance flag alone still read as a pass [8]. In spike 2, three hand-written profile shapes over the toolkit's class IRIs each found a focus node and each fired on a malformed node, and the same file as a boundary still left 612 of the extended graph's 630 typed subjects untargeted [13].

The F Prime run showed the report at work on instance data. A record of the dictionary table re-kinded as a `parameter`, a kind the model does not define, arrived typed only by its source class, so no derived shape targeted it and SHACL reported nothing on it. With `fail_on_breach`, holonic checked only the injected nodes for untargeted types and reported that record as the single untargeted node at Violation. Without it, the record was one of 3,022 untargeted nodes at Info, and only a filter on the dictionary's base found it [13].

Weft's built guards assert reach in the test suite. The profile's shapes select their focus nodes with SPARQL targets over the toolkit's metaclass IRIs, and every element of the derived graph is typed with its metaclass's schema `$id` (R2.1). A test asserts that each Violation-severity shape selects at least one focus node in the derivation of the corpus model and that the corpus conforms with an empty report (R4.5), and a second test asserts that a model breaking each rule draws a result on that rule. A test also regenerates the metaclass table from the schema and compares it wherever a contributor's checkout holds the schema (no CI job holds it), so the class IRIs the shapes target and the IRIs the derivation emits come from one source (decision 0012). These tests prove reach on the corpus, which is a model written to exercise every stereotype and trace property (AGENTS.md rule 8, R4.4); they do not prove reach on a user's model. specl records the reason a comparison of artifacts is not enough on its own, after a property declared as a datatype property was emitted as a literal for eleven releases while every consistency check passed, because the declaration and the emission agreed and the declaration was wrong [18].

The planned guards check reach on each model a project validates. Membrane validation of a version holon applies the policy shapes from the holon's boundary and reports each violation with the focus node's IRI (R6.3), and holonic's untargeted-node report then states which typed nodes no shape covered. Which severity Weft's holons declare for untargeted nodes, and whether a normative-graph boundary covers the toolkit's other metaclasses with shapes or exempts them with `cga:permitsType`, are open (OQ6). For intents, every property an intent shape requires at Violation severity is produced by one of the intent's queries, and a test asserts it per intent (R7.4, planned), by the same reasoning as AGENTS.md rule 7.

[RESULT: the untargeted-node report for the stand-in's version holon under the profile's shapes, pending R6.3 and work item 2.]

## 7 Related work and the OpenMBEE ecosystem

Flexo MMS [19] versions RDF with branches and immutable locks, materializes snapshots for referenced commits, and exposes a SPARQL endpoint per ref, and flexo-mms-sysmlv2 [20] implements the standard SysML v2 API on it (decision 0001). Git has no equivalent of these features. While Flexo is the stronger store for querying across versions and projects, decision 0001 keeps git as the record, because making Flexo the record requires every user to deploy a model server. [Decision 0015](../decisions/0015-flexo-mirror-extension.md) commits Weft to git as the only integration point and builds the tier 1 one-way mirror into Flexo as an optional extension in a separate repository, offered because the OpenMBEE community uses Flexo; edits returning from Flexo to git (tier 2) stay out of plan.

flexo-mms-sysmlv2 also maps SysML v2 API JSON to RDF, and the two mappings differ in ways that matter to a consumer that reads both ([graph contract](../graph-contract.md), Differences from Flexo's RDF). At commit `61d1c9d`, Flexo types elements with `https://www.omg.org/spec/SysML#<key>`, mints `urn:sysmlv2:element:<id>` for every element on every deployment, and keeps the order of multi-valued properties only in a serialized JSON string. Weft types elements with the schema's `$id`, mints a project's elements under the project's base, and keeps `ownedRelationship` order as an `rdf:List`. Neither graph asserts the metaclass hierarchy, so neither answers `?x a sysml:Feature` for a part usage without one. A report to the flexo-mms-sysmlv2 maintainers raising these points is drafted in the repository ([Flexo report draft](flexo-sysmlv2-rdf.md)) and not filed.

sysml-toolkit [15] is one of three SysML v2 implementations Weft considered (decision 0002). OpenSysML [21] is a Go implementation that executes actions and state machines and accepts state-machine constructs outside the SysML v2 grammar. The OMG pilot implementation is the reference implementation and runs on Java and Eclipse. Weft uses sysml-toolkit because it is reachable in process from Python and rejects constructs outside the grammar, so model text that passes Weft's checks is portable to any implementation that follows the grammar. Behavioral execution is out of scope (OQ8).

specl [17] supplies the graph-contract discipline Weft carries to SysML v2, and holonic [16] supplies the holon structure, portals, membrane validation, and provenance recording that the intents use. OSLC [30] supplies the link properties for trace links, and PROV-O [28] the provenance vocabulary. For collecting linked data, Hydra, VoID, and TREE describe how data is fetched, and ODRL's purpose constraints govern access by stated purpose; decision 0010 adds a statement of what a process requires, checked by SHACL.

F Prime's modeling language, FPP, generates component and port code from its own model [2, 24]. Requirements, verification, rationale, and traceability are outside that model, and the gap between requirements and implementation is where the agents in the demonstration work.

## 8 Limitations and future work

Most of what the four outcomes need is planned. The projection (R3), the adapters (R5), the version and model holons (R6), the intents (R7), the reports (R8), the MCP service (R9), and the toolkit identity patches (R11) are not started, and the demonstration and the measurement depend on them through the work items in the proposal [2]. Of the four outcomes, the policy shapes of the second and the trace links of the first are the built parts.

The namespace of Weft's own vocabulary (the toolkit properties, the projection terms, the profile, and the model holon's terms) is undecided until [zwelz3/weft#15](https://github.com/zwelz3/weft/issues/15) chooses it, so every Weft term is labeled draft (R3.2), and a later change to it is a data migration. The IRI patterns for the model holon, the version holons, and the portal templates are not yet in the graph contract.

At tier 0 an intent guides an agent and does not restrict it, and the agent's identity in a provenance record is the name its MCP client reports. Enforcement and authentication are tier 1 questions, and the research spike that precedes them has not started.

The abstract lists allocation of function to components among what an MBSE process produces, and no model in the repository uses SysML allocation, so the demonstration does not show it. The demonstration rests on one component of one framework, a model written from FPP rather than ahead of it, and a pairing of refs and data that F Prime's history does not contain. The measurement's ground truth is partial and small, and its language model is not open source, which the call allows as a commercial technology integrated with open-source tooling.

The commitment that validation needs no network access is not yet asserted by a test run with the network disabled (R1.5). OWL reasoning over the exported classes is deferred (OQ1), and with it most of the value of the BFO and CCO alignments the stereotype decisions state (decisions 0005 to 0008), whose alignment file is not yet written (R4.3). Spike 1 measured identifier churn on toolkit 0.10.2, and the measurements have not been re-run on the pinned 0.13.0.

## 9 Conclusion

An MBSE process gives spec-driven development a specification with decomposed requirements, verification methods, interfaces, and allocations, and SysML v2 gives that specification a standard route into RDF through OMG's metaclass IRIs. Weft's package derives that graph from textual notation in git, types each element with OMG's IRI, links requirements to tests as object properties, and validates project policy with shapes that the corpus is tested to reach. The gap query across the model and its sources, the task context gated by membrane validation, and the provenance that names the commit an agent read are designed in decision records and requirements to run on holonic and MCP, and are not built. The measurement on F Prime's history tests whether the service's answer gives an agent more of F Prime's requirement-to-test links than a Markdown design document or the source tree, and its result is reported either way. Identifiers that follow the source text through edits, and membrane validation that reports which nodes no shape reached, are the two pieces of work on which trust in such a thread depends.

## Acknowledgments

[ACKNOWLEDGMENTS: contributors, reviewers, and funding, to be written by the maintainer.]

## References

1. Weft. `https://github.com/zwelz3/weft`, `main` at commit `ea2c52b069a3b011e58f42aa96a23d18dd81264b`. Apache-2.0. Includes `AGENTS.md` (working rules), `README.md`, and the decision records in `docs/decisions/` (0001 to 0015).
2. OpenMBEE Workshop 2027 submission proposal. `docs/outreach/openmbee-2027-proposal.md` in [1] at `ea2c52b`, which holds the submitted abstract (`https://github.com/zwelz3/weft/pull/83`), and its revision on the branch `claude/busy-gauss-gt7wiq-talk-narrative` at commit `600053b5ecbc575a84d36ed3728c53366e355218`, not merged.
3. Weft build plan. `docs/SPEC.md` in [1] at `ea2c52b`, version 0.0.3.
4. Weft graph contract. `docs/graph-contract.md` in [1] at `ea2c52b`, contract version 0.4.0.
5. Weft profile. `docs/profile.md`, `src/weft/library/WeftProfile.sysml`, and `src/weft/shapes/weft-profile.ttl` in [1] at `ea2c52b`.
6. Decision 0010, the model holon. `docs/decisions/0010-model-holon.md` in [1] at `ea2c52b`, with its probe in `spike/holons/model_holon_probe.py`.
7. Decision 0015, the Flexo MMS mirror as an optional extension. `docs/decisions/0015-flexo-mirror-extension.md` in [1] at `ea2c52b`, merged in `https://github.com/zwelz3/weft/pull/84`.
8. Weft open questions. `docs/OPEN-QUESTIONS.md` in [1] at `ea2c52b` (OQ1 to OQ17).
9. MCP service plan. `docs/plans/mcp-service.md` in [1] at `ea2c52b`.
10. Example intents. `docs/plans/intent-examples.md` in [1] at `ea2c52b`.
11. Intent enforcement spike. `docs/plans/intent-enforcement-spike.md` in [1] at `ea2c52b`.
12. Toolkit identity patch series. `docs/plans/toolkit-identity-patch.md` in [1] at `ea2c52b`.
13. Spike results. `spike/RESULTS.md` in [1] at `ea2c52b` (spike 1 M1 to M6, spike 2 steps 1 to 4, and the F Prime ComCcsds results), with `spike/fprime/`.
14. Toolkit patch series. `toolkit/patches/` and `toolkit/patches/README.md` in [1] at `ea2c52b` (patches `0001` to `0003`).
15. sysml-toolkit. `https://github.com/Open-MBEE/sysml-toolkit`, release 0.13.0 at commit `c8d256bdf6638d3f867e61850df332da43a0f9e9`. Apache-2.0.
16. holonic. `https://github.com/zwelz3/holonic`, `main` at commit `48e4778be2fd8700cf7b0c6fba3b6d73b0966f8d`. MIT.
17. specl. `https://github.com/zwelz3/specl`, release 1.0.0 at commit `94db7f63e35a8370108a387df4f610133c35bec3`. MIT.
18. specl working rules. `CLAUDE.md` in [17] at `94db7f6` (rules 1, 5, 7, 8, 10, and 11).
19. Flexo MMS layer 1 service. `https://github.com/Open-MBEE/flexo-mms-layer1-service`. [REF: commit or release to cite; the repository records no review of it.]
20. flexo-mms-sysmlv2. `https://github.com/Open-MBEE/flexo-mms-sysmlv2`, commit `61d1c9da77e1f0eebd4734290b8bb04fb04162f0`.
21. OpenSysML. `https://github.com/Open-MBEE/OpenSysML`, documentation reviewed with `main` at `a5bd7eb7d8462ff1308cfab7b1046f58245e3d53` on 2026-10-08.
22. OMG SysML v2 JSON schema, revision 20250201, as pinned by SHA-256 in sysml-toolkit's `tools/fetch-spec-refs.pins` at [15]. Class IRIs of the form `https://www.omg.org/spec/SysML/20250201/<Metaclass>`; Weft's table generated from it is `src/weft/data/sysml-metaclasses.json` in [1]. [REF: OMG document number and URL of the published schema.]
23. OMG SysML v2 API and Services, JSON-LD contexts, as surveyed in OQ16 of [8]. [REF: OMG document number and URL; the repository describes the contexts and does not cite a URL.]
24. F Prime. `https://github.com/nasa/fprime`, commit `433db6e24b6509130ff50ebf7d27920ab60b04e8`, with pull request 6174 merged as commit `fa2fe5654e386171111cc659cefaa13afd4e9e09`. Apache-2.0.
25. F Prime ComCcsds stand-in data and model. `data/fprime-comccsds/` and `models/fprime-comccsds/` in [1] at `ea2c52b`, with the model committed as `659059a23f926084db5d826b4342a9e156df8cd4` and `59fe8e9fca405015b652983a3805d70608f6a534`.
26. RDF 1.1 Concepts and Abstract Syntax, W3C Recommendation. [REF: URL and date, not fetched while drafting.]
27. Shapes Constraint Language (SHACL), W3C Recommendation; namespace `http://www.w3.org/ns/shacl#`. [REF: URL and date, not fetched while drafting.]
28. PROV-O, the PROV Ontology, W3C Recommendation; namespace `http://www.w3.org/ns/prov#`. [REF: URL and date, not fetched while drafting.]
29. Model Context Protocol specification. [REF: URL and specification version, not fetched while drafting.]
30. OSLC Requirements Management vocabulary; namespace `http://open-services.net/ns/rm#`. [REF: specification URL and version.]
31. OpenMBEE Workshop 2027 call for contributions, read from a saved copy of `https://easychair.org/cfp/openmbee2027` on 2026-12-01, and the workshop website's source, `Open-MBEE/openmbee-workshops.github.io` at commit `a3123dc`, as recorded in [2].
