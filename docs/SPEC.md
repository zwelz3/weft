---
spec_id: weft-001
title: Weft, a SysML v2 digital thread with git as the record
spec_base: https://zwelz3.github.io/weft/spec.ttl#
version: 0.0.3
status: draft
authors: [zwelz3]
---

<!--specl
created: 2026-12-03
-->

# Intent

Weft derives a digital thread from a SysML v2 model kept as textual notation in git. It parses and checks the model with sysml-toolkit, derives a normative RDF graph and a projection from it, organizes the graphs and their sources as holons with holonic, validates project policy with SHACL, and serves what one process needs from the model to a person or an agent through intents.

# Purpose

This specification states what Weft builds, as requirements with acceptance criteria and an implementation status, so that the build issues cite items rather than restating them and progress is computed from the items. The accepted decisions are in `docs/decisions/`, the open questions in `docs/OPEN-QUESTIONS.md`, and the briefs each requirement group comes from in `docs/plans/`. A requirement states what is built; the reasons are in the decision it cites (AGENTS.md rule 2).

# Requirements

## R1 Repository and build

- R1.1 Every dependency resolved from source MUST be pinned by commit, and the pins MUST agree across the decisions, `toolkit/pins.toml`, `pyproject.toml`, `pixi.toml`, and `docs/VERSIONS.md` (AGENTS.md rule 12).
  - priority: MUST
  - implementation: verified
  - constrains: Repository
  - acceptance: Given a checkout, when the pin tests run, then they fail if any pin in one artifact differs from the same pin in another.
  - verifiedBy: src/weft/test/test_pins.py::test_toolkit_and_library_pins_agree
  - verifiedBy: src/weft/test/test_pins.py::test_holonic_pin_agrees
  - verifiedBy: src/weft/test/test_pins.py::test_ci_and_the_build_script_read_the_pin_file

- R1.2 One script MUST build the sysml-toolkit bindings from the pinned commit with the patch series in `toolkit/patches/` applied in name order, and CI and local builds MUST both use it (decision 0011).
  - priority: MUST
  - implementation: implemented
  - constrains: ToolkitBuild
  - acceptance: Given the pin file and an empty patch series, when `scripts/build_toolkit.py` runs, then it produces a wheel of the toolkit at the pinned commit.
  - acceptance: Given a patch that does not apply, when the script runs, then it exits non-zero and names the patch.

- R1.3 The handoff hook MUST rewrite the generated repository-state block of `.claude/handoff.md` from git and keep every other line (AGENTS.md rule 17).
  - priority: MUST
  - implementation: verified
  - constrains: HandoffHook
  - acceptance: Given a handoff file with notes and a stale state block, when the hook runs, then the notes survive and the state block reflects the checkout.
  - verifiedBy: src/weft/test/test_handoff.py::test_notes_survive_and_state_is_rewritten
  - verifiedBy: src/weft/test/test_handoff.py::test_text_outside_the_generated_block_survives

- R1.4 Documents in the repository MUST NOT state that an information content entity bears a role; a role inheres in the material entity that carries the information content entity's concretization (decision 0005).
  - priority: MUST
  - implementation: verified
  - constrains: Repository
  - acceptance: Given the decision records and plans, when the role check runs, then every sentence that has an information content entity bear a role either states the concretization path or rejects the claim.
  - verifiedBy: src/weft/test/test_bfo_roles.py::test_no_document_has_an_ice_bear_a_role
  - verifiedBy: src/weft/test/test_bfo_roles.py::test_concretization_axioms_route_through_inherence

- R1.5 Every check, derivation, validation, and intent run MUST resolve shapes, vocabularies, and libraries from the installed package or the checkout, with no network request (AGENTS.md rule 9).
  - priority: MUST
  - implementation: not-started
  - constrains: Derivation, Validation, IntentRunner
  - acceptance: Given a checkout and an installed package with network access disabled, when the full test suite runs, then every test that derives, validates, or runs an intent passes.

## R2 Normative graph

- R2.1 Weft MUST derive the normative graph from sysml-toolkit's JSON for a project, typing each element by the class IRI the toolkit's own JSON Schema gives its metaclass.
  - priority: MUST
  - implementation: not-started
  - constrains: Derivation
  - acceptance: Given the stand-in model, when the derivation runs, then every element in the toolkit's JSON appears once in the graph with an `rdf:type` equal to its metaclass's schema `$id`.

- R2.2 The derivation MUST decide each reference-valued property's range from the toolkit's JSON Schema before emitting it, emit references only as IRIs, and fail on a property whose range it cannot decide (AGENTS.md rule 5).
  - priority: MUST
  - implementation: not-started
  - constrains: Derivation
  - acceptance: Given the stand-in model, when the derivation runs, then no reference-valued property is emitted as a literal and the range-gap report is empty.
  - acceptance: Given a JSON element whose property has no schema range, when the derivation runs, then it fails and names the metaclass and property.

- R2.3 The derivation MUST mint element IRIs under the base the project's configuration names, mint requirement IRIs from declared short names, keep OMG's identifiers for standard-library elements, and never invent a base (decision 0009, AGENTS.md rule 4).
  - priority: MUST
  - implementation: not-started
  - constrains: Derivation
  - acceptance: Given a configuration naming a base, when the derivation runs, then every project element's IRI starts with that base and every requirement with a declared short name is minted from it.
  - acceptance: Given a project with no configured base, when the derivation runs, then it fails and mints nothing.

- R2.4 The derivation MUST pass the toolkit a project-relative source name for each file, so that the same project checked out at two paths derives the same element IRIs.
  - priority: MUST
  - implementation: not-started
  - constrains: Derivation
  - acceptance: Given one project checked out at two absolute paths, when each is derived, then the two graphs are isomorphic.

- R2.5 The derivation MUST represent `ownedRelationship` as an `rdf:List` in the metamodel's order, and SHOULD decide the representation of every other ordered property from the KerML metamodel rather than an allowlist (OQ7).
  - priority: MUST
  - implementation: not-started
  - constrains: Derivation
  - acceptance: Given an element with three owned relationships, when the derivation runs, then a SPARQL query over `rdf:rest*/rdf:first` returns them in source order.

## R3 Projection

- R3.1 Weft MUST derive the projection from the normative graph by CONSTRUCT queries kept as `.rq` files, one per projection class or link.
  - priority: MUST
  - implementation: not-started
  - constrains: Projection
  - acceptance: Given the normative graph of the stand-in model, when the projection runs, then every requirement, component, satisfy claim, and verification link in the model appears in the projection.

- R3.2 The projection vocabulary MUST be minted under the example namespace chosen for Weft's own terms until zwelz3/weft#15 chooses the domain, and each term MUST be labeled draft until then.
  - priority: MUST
  - implementation: not-started
  - constrains: Projection
  - acceptance: Given the projection vocabulary file, when its terms are read, then every term is under the example namespace and carries a draft status annotation.

- R3.3 The projection MUST emit `proj:verifiedBy` from a requirement to each verification case that verifies it, typed `proj:VerificationCase`.
  - priority: MUST
  - implementation: not-started
  - constrains: Projection
  - acceptance: Given a requirement verified inside the objective of a verification case, when the projection runs, then the requirement has a `proj:verifiedBy` link to that case.

## R4 Profile

- R4.1 Weft MUST ship `library/WeftProfile.sysml` defining the Component, Interface, Process, and Material artifact stereotypes and the trace metadata, and `sysmlv2 check --strict` MUST pass on it.
  - priority: MUST
  - implementation: not-started
  - constrains: Profile
  - acceptance: Given the profile package, when `sysmlv2 check --strict` runs on it, then it reports no error.

- R4.2 The trace metadata MUST hold external keys (an issue key, a commit hash, a test identifier), and the derivation MUST resolve each key to an IRI through the project's key configuration and emit the OSLC property as an object property.
  - priority: MUST
  - implementation: not-started
  - constrains: Profile, Derivation
  - acceptance: Given a requirement whose trace metadata names a test identifier, when the derivation runs, then the graph links the requirement to the test's IRI by `oslc_rm:validatedBy` and holds no literal for the key.

- R4.3 Every alignment row the stereotype decisions define MUST have exactly one axiom in `ontology/weft-profile-alignment.ttl`, and every axiom MUST name an existing row.
  - priority: MUST
  - implementation: not-started
  - constrains: Profile
  - acceptance: Given decisions 0005 to 0008 and the alignment file, when the alignment test runs, then it fails on a row with no axiom and on an axiom with no row.

- R4.4 A model in the repository MUST use every stereotype and every trace property, and a test MUST fail if one is unused (AGENTS.md rule 8).
  - priority: MUST
  - implementation: not-started
  - constrains: Profile
  - acceptance: Given the corpus models, when the coverage test runs, then it fails if any stereotype or trace property appears in none of them.

- R4.5 Every property a profile or policy shape requires at Violation severity MUST be produced from SysML textual notation by the derivation (AGENTS.md rule 7).
  - priority: MUST
  - implementation: not-started
  - constrains: Profile, Derivation
  - acceptance: Given every shape shipped with Weft, when the satisfiability test runs, then each property required at Violation severity appears in the derivation of the corpus models.

## R5 Adapters

- R5.1 A dictionary adapter MUST turn the F Prime dictionary into a source holon whose channels, events, and commands are linked to the component that defines them.
  - priority: MUST
  - implementation: not-started
  - constrains: DictionaryAdapter
  - acceptance: Given the stand-in dictionary, when the adapter runs, then the source holon holds the four drop-count telemetry channels of the component that satisfies SVC-COMQUEUE-013.

- R5.2 A test inventory adapter MUST turn the test inventory into a source holon in which each test is linked to the requirement identifiers it is tagged with.
  - priority: MUST
  - implementation: not-started
  - constrains: TestInventoryAdapter
  - acceptance: Given `trace/tests.csv` from the stand-in data, when the adapter runs, then five tests are linked to SVC-COMQUEUE-013.

- R5.3 A test result adapter MUST turn a JUnit report into a source holon recording each test's latest outcome and the commit it ran at.
  - priority: MUST
  - implementation: not-started
  - constrains: TestResultAdapter
  - acceptance: Given a JUnit report for the five tests of SVC-COMQUEUE-013, when the adapter runs, then each test's outcome and commit are in the source holon.

- R5.4 An issue adapter SHOULD read issue state from an issue system as a separate step that writes a source holon with its synchronization time, and validation and reports MUST NOT call it (OQ13).
  - priority: SHOULD
  - implementation: not-started
  - constrains: IssueAdapter
  - acceptance: Given a recorded issue export, when the adapter runs, then each issue's key, status, and resolution are in the source holon with the export's timestamp.

## R6 Holons

- R6.1 Weft MUST mint one version holon per recorded ref, holding that ref's normative graph as an interior graph and its projection in the holon's projection layer (decision 0003), and naming the commit the ref resolved to.
  - priority: MUST
  - implementation: not-started
  - constrains: Holons
  - acceptance: Given two tags of the stand-in model, when the holons are built, then each tag has its own version holon and each names its commit.
  - acceptance: Given a version holon, when its layers are read, then the normative graph is registered by `cga:hasInterior` and the projection by `cga:hasProjection`.

- R6.2 Weft MUST build one model holon per project configuration that reaches each version holon and each source holon through a portal.
  - priority: MUST
  - implementation: not-started
  - constrains: Holons
  - acceptance: Given a project with two refs and two source holons, when the model holon is built, then a portal query from it reaches all four.

- R6.3 Membrane validation of a version holon MUST apply the project's policy shapes from its boundary to its interior and report each violation with the focus node's IRI.
  - priority: MUST
  - implementation: not-started
  - constrains: Holons, Validation
  - acceptance: Given a model with a requirement that has no verification method, when the version holon is validated, then the report names that requirement.

## R7 Intents

- R7.1 The intent runner MUST run an intent on a recorded ref and a focus element, build a working holon from the intent's queries, validate it against the intent's shape, and record the run's provenance with the agent and the commit.
  - priority: MUST
  - implementation: not-started
  - constrains: IntentRunner
  - acceptance: Given an intent and a ref, when the runner runs it, then the working holon's context graph holds a `prov:Activity` associated with the agent that used the commit the ref resolved to.

- R7.2 Weft MUST ship the verification status intent for a requirement, which holds the requirement, its satisfy claims, the verification cases that verify it, and the latest result of each case's tests.
  - priority: MUST
  - implementation: not-started
  - constrains: IntentRunner
  - acceptance: Given the complete fixture for SVC-COMQUEUE-013, when the intent runs, then the working holon conforms.
  - acceptance: Given the fixture with the test results removed, when the intent runs, then the report has a Violation that names the missing property and no content is returned.

- R7.3 Weft MUST ship the verification task intent for a requirement, which holds the requirement, its verification method, the satisfying component, the dictionary rows that component defines, and its existing tests.
  - priority: MUST
  - implementation: not-started
  - constrains: IntentRunner
  - acceptance: Given the stand-in model, dictionary, and test inventory, when the intent runs on SVC-COMQUEUE-013, then the working holon conforms and holds the four drop-count channels.
  - acceptance: Given the dictionary withheld, when the intent runs, then the report has a Violation that names the missing property.

- R7.4 Every property an intent requires at Violation severity MUST be produced by one of the intent's queries, and intents MUST reuse a shared query rather than restate it.
  - priority: MUST
  - implementation: not-started
  - constrains: IntentRunner
  - acceptance: Given every intent Weft ships, when the intent test runs, then each required property is produced by one of that intent's queries and the satisfy-claim query exists once.

- R7.5 A test MUST run every intent Weft ships against a model in this repository (AGENTS.md rule 8).
  - priority: MUST
  - implementation: not-started
  - constrains: IntentRunner
  - acceptance: Given the intents directory, when the coverage test runs, then it fails if an intent has no fixture run.

## R8 Reports

- R8.1 Weft MUST render a requirements traceability matrix with one row per requirement, listing its parent, derived requirements, satisfying elements with the verdict of each claim, verification cases, issues, commits, and tests.
  - priority: MUST
  - implementation: not-started
  - constrains: Reports
  - acceptance: Given the stand-in model and its adapters, when the matrix is rendered, then SVC-COMQUEUE-013's row lists its satisfying component and its five tests.

- R8.2 Weft MUST render a gap analysis listing requirements with no satisfying element, no verification, or no issue, components no requirement concerns, and satisfy claims the toolkit reports as violated.
  - priority: MUST
  - implementation: not-started
  - constrains: Reports
  - acceptance: Given a model with one unverified requirement and one violated satisfy claim, when the gap analysis is rendered, then both appear and nothing else does.

- R8.3 Weft SHOULD measure architecture maturity with a registry of query files, each with an identifier, a description, and the element kinds it applies to, and a test MUST run every registered query against the corpus.
  - priority: SHOULD
  - implementation: not-started
  - constrains: Reports
  - acceptance: Given the registry, when the maturity report runs, then every registered query reports a value for the corpus model.

## R9 MCP service

- R9.1 The service MUST offer `check`, `lint`, `describe_element`, `list_members`, `apply_transformation`, and `render_view` over sysml-toolkit, running as a local process over standard input and output.
  - priority: MUST
  - implementation: not-started
  - constrains: McpService
  - acceptance: Given a file with a known error, when an MCP client in the same process calls `check`, then the finding carries a source span; given the stand-in model, then there is none.
  - acceptance: Given a `rename` through `apply_transformation`, when the files are compared, then only the renamed element's text and its references changed.

- R9.2 The service MUST offer `validate`, which runs the project's policy shapes over a version holon derived from the working tree or a recorded ref.
  - priority: MUST
  - implementation: not-started
  - constrains: McpService
  - acceptance: Given a model that passes sysml-toolkit's checks and has a requirement with no verification method, when `validate` runs, then it reports that requirement.

- R9.3 The service MUST offer `list_intents` and `run_intent`, and `run_intent` MUST read recorded refs only and return no content when the working holon's report has a Violation.
  - priority: MUST
  - implementation: not-started
  - constrains: McpService
  - acceptance: Given the verification status intent with test results withheld, when `run_intent` is called, then it returns the Violation and no content.
  - acceptance: Given a successful run, when its provenance is read, then it names the agent and the commit.

- R9.4 The capture tools MUST write only inside the checkout the service was started in, and the service MUST NOT commit, push, or open pull requests.
  - priority: MUST
  - implementation: not-started
  - constrains: McpService
  - acceptance: Given a transformation whose target path is outside the checkout, when it is called, then it is refused and no file is written.

## R10 Command line

- R10.1 Weft MUST provide a `weft` command that derives the graphs, validates them, runs an intent, and renders each report on a git checkout, exiting non-zero on a Violation.
  - priority: MUST
  - implementation: not-started
  - constrains: Cli
  - acceptance: Given the stand-in project, when `weft validate` runs on a model with a Violation, then it exits non-zero and prints the focus node.

## R11 Toolkit identity patch series

- R11.1 Patch 1 MUST keep each element's id across the toolkit's own transformations by span correspondence.
  - priority: MUST
  - implementation: not-started
  - constrains: IdentityPatches
  - acceptance: Given a package with three positional `satisfy` usages, when a member is inserted above them through the transformation API, then each usage keeps its id.

- R11.2 Patch 2 MUST record only the ids that diverge from the derived ones in a sidecar file beside the source.
  - priority: MUST
  - implementation: not-started
  - constrains: IdentityPatches
  - acceptance: Given an edit that moves one element's derived id, when the sidecar is written, then it holds exactly that element's id.

- R11.3 Patch 3 MUST rebase ids across an edit made outside the toolkit by diffing the text.
  - priority: MUST
  - implementation: not-started
  - constrains: IdentityPatches
  - acceptance: Given a member added above three `satisfy` usages in an editor, when the rebase runs, then each usage keeps its id.

- R11.4 Patch 4 SHOULD carry explicit ids through elided CBOR in an exception section, and waits on acceptance of its design.
  - priority: SHOULD
  - implementation: not-started
  - constrains: IdentityPatches
  - acceptance: Given a session holding explicit ids, when it is written as elided CBOR and read back, then every explicit id survives and elision is kept.

## R12 Ontology export and derived shapes

- R12.1 Weft SHOULD export a model's definitions as OWL classes, specialization as `rdfs:subClassOf`, and usages as restrictions on their owner's class, inheriting the profile's alignment (OQ4).
  - priority: SHOULD
  - implementation: not-started
  - constrains: OntologyExport
  - acceptance: Given the pump library model, when the export runs, then each definition is an `owl:Class` and each stereotyped definition carries its alignment axiom.

- R12.2 Weft SHOULD derive SHACL shapes for instance data from a model's definitions (OQ6).
  - priority: SHOULD
  - implementation: not-started
  - constrains: DerivedShapes
  - acceptance: Given a part definition with a mandatory attribute, when shapes are derived, then an instance without that attribute fails validation.

# Design Considerations

- DN1 Normative graph (R2). The normative graph is the model's content as RDF, derived from the SysML v2 API JSON that sysml-toolkit emits. `docs/graph-contract.md` states its IRIs and triples; spike 1 prototyped the derivation in `spike/normative/`.
- DN2 Projection (R3). The projection restates the normative graph in the thread's own vocabulary, which the queries and reports read. It occupies the version holon's projection layer, which holonic defines as the data a holon offers to other holons, and a portal without `cga:sourceLayer` reads it (decision 0010). Spike 1 prototyped it in `spike/projection/`.
- DN3 Profile (R4). The profile is the SysML v2 library package that marks the element kinds the thread tracks and carries trace links (`docs/plans/profile-brief.md`, zwelz3/weft#21).
- DN4 Adapters (R5). An adapter turns a source outside the model into a source holon. The stand-in data is under `data/fprime-comccsds/`.
- DN5 Holons (R6). Decision 0010 places each recorded ref's derived graphs in a version holon and the project's description in one model holon, which reaches the version and source holons through portals.
- DN6 Intents (R7). An intent is a SHACL shape graph of what a consumer must hold to carry out one process, with one CONSTRUCT query per input, run in an ephemeral working holon (decision 0010, `docs/plans/intent-examples.md`).
- DN7 Reports (R8). Each report is a set of SPARQL queries over the projection and the adapter holons, rendered by a command on a git checkout (`docs/plans/adopter-capabilities.md`, capability C4).
- DN8 MCP service (R9). One local MCP service gives an agent a capture direction (write and check the model) and a serve direction (run intents) (`docs/plans/mcp-service.md`). A decision record fixes the tool contract, transport, write scope, and packaging before its code.
- DN9 Toolkit identity patch series (R11). `docs/plans/toolkit-identity-patch.md` states the series. Identity follows the source text, so an element keeps its id across edits that do not change it.

# User Stories

- US1 As a systems engineer, I edit the SysML v2 text in a pull request and see the policy violations and the changed thread before the change merges.
  - role: P1
  - benefit: the model is reviewed like code and its trace links are checked at review time
  - acceptance: Given a pull request that removes a requirement's verification, when CI runs, then the report names the requirement and the check fails.

- US2 As a developer working with an agent, I give the agent the verification task for a requirement and it receives only what the task needs, checked for completeness, with the commit it read.
  - role: P2
  - benefit: the agent works from reviewed requirements and interfaces rather than from a prompt
  - acceptance: Given the verification task intent on SVC-COMQUEUE-013, when the agent calls `run_intent`, then it receives the requirement, the component, its four channels, and its tests, with provenance.

- US3 As a program lead, I render the traceability matrix and gap analysis from a tag without a server.
  - role: P3
  - benefit: reports reflect the reviewed record and need no infrastructure
  - acceptance: Given a checkout at a tag, when the reports are rendered, then they run without network access and name the tag's commit.

# Personas
<!--specl: prose-->

- P1 Systems engineer
  - prefLabel: systems engineer
- P2 Software developer
  - prefLabel: software developer
  - altLabel: agent operator
- P3 Program lead
  - prefLabel: program lead

# Agents
<!--specl: prose-->

- AG1 Zach Welz
  - prefLabel: zwelz3
