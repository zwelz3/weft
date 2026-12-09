# 0019. An optional MBSE guide extension gives agents a reference package, scaffolds, and a process model

- Status: accepted 2026-12-09, with choice 5 at its alternative (the packaged reference package behind the start-up option `--guide`), choice 15 at its option c, and every other numbered choice under Decisions for the maintainer at its default
- Date: 2026-12-09
- Precedent: [0017](0017-mcp-service.md), whose optional extra `weft[mcp]` places an optional MCP server in the `weft` package; [0015](0015-flexo-mirror-extension.md), which makes an extension that no core feature needs optional
- Amends: [0009](0009-iri-bases.md), which names the profile and the projection terms as the only namespaces Weft mints into (Amendment of decision 0009); [0017](0017-mcp-service.md), whose start-up options gain `--guide` (Amendment of decision 0017)
- Plan: [docs/plans/guide-extension.md](../plans/guide-extension.md)

## Context

Decision [0017](0017-mcp-service.md) gives an agent tools to edit SysML v2 text until sysml-toolkit's checks and the project's policy shapes pass, and tools to run an intent on a recorded ref. The tools state what a model is allowed to be. They state nothing about how a model is built: which elements a system model usually has, in what order a systems engineer defines them, and what a finished requirement breakdown, interface definition, action flow, or state machine looks like. An agent that receives only 0017's tools writes SysML that passes the checks and follows no method.

The maintainer stated on 2026-12-08 that adoption depends on how well the service trains an agent through the context it receives. The maintainer asked for an extension that gives agents basic MBSE knowledge for authoring, editing, and refactoring models and for the process of systems engineering, including recommendations. The maintainer named the process half the more important one, because many people can use an agent to produce a model and few know the order in which to define requirements, break them down, define interfaces, and write action flows or state machines. The process half aligns with intents (decision [0010](0010-model-holon.md), OQ17), which state what one process needs from the model.

The maintainer set these constraints in the same direction:

- The extension is optional. Weft's core does not need it, and it does not amend decision 0017.
- Creating a model is instantiating a template. A scaffold is injected once into a project already initialized in a SysML editor, as a forge template is, and later edits go through 0017's capture tools and `check`. The scaffold follows its own rules, because it creates files rather than editing a model.
- A small, abstract, generic reference package in SysML v2 covers the process model and a reference architecture, and Weft's derivation makes it queryable as RDF.
- Process steps are `action def`s with entry and exit criteria, and "what next" is computed from the model.
- The default process uses the names of the ISO/IEC/IEEE 15288 technical processes, and no standard's text and no proprietary method content.
- The extension works with any MCP-capable harness and agent, so it ships no provider-specific file (no `CLAUDE.md`, no `SKILL.md`).
- The first user is the maintainer, on Weft and on other projects.
- A demonstration at the OpenMBEE Workshop 2027 is a stretch goal and not a requirement. It is shown as an incentive for MBSE-driven agentic processes, separate from the talk's thesis on RDF graph-based model-driven development.

On 2026-12-09 the maintainer decided that the extension lives within Weft, as one optional extra of this repository, and not in a repository of its own. The maintainer also directed that Weft's documentation show a team how to model its own process and supply its own templates, including how to make its own templates the ones `scaffold` injects by default.

On 2026-12-09 the maintainer accepted this record. Choice 5 takes the packaged reference package behind a start-up option, `--guide`, which amends decision 0017's start-up options and none of its tools. Choice 15 takes option c. Every other choice takes its default.

The facts below were established on 2026-12-09 against the sysml-toolkit bindings built from `c8d256b` with the patch series of `toolkit/patches/`, the standard library at `de1070a`, and Weft at `80492b7`.

- `sysmlv2.check` accepts the nine units of the plan together with no finding: the reference package, the scaffolded `Heater` package, six worked-example packages, and a tailoring package. The bindings do not report unused private imports ([zwelz3/weft#125](https://github.com/zwelz3/weft/issues/125)), so the units are not verified against `sysmlv2 check --strict`.
- `sysmlv2.check` reports `validateMetadataFeatureAnnotatedElement` when `ScaffoldRecord`, restricted to `SysML::Package`, is applied to a part definition, and `validateMetadataFeatureBody` when its body names a feature the definition does not have. A body that omits a feature declared `[1]` checks with no finding, so the metadata does not require its values.
- `decide`, `allocation`, `verification`, `entry`, and `exit` are keywords of the textual notation, so a usage or feature with one of those names does not parse.
- `weft.toolkit.export_texts` and `weft.normative.derive`, given the reference package as the source `weft/guide/MbseReference.sysml` and the plan's eight project units, with a configuration that names a base for the project and for the library package `MbseReference`, gave a normative graph of 42,907 triples. 1,098 distinct IRI subjects were under the reference base and 701 under the project's base (decision [0014](0014-library-package-element-bases.md)). The project's `Heater::HeaterSystem` reached the reference's `SystemOfInterest` through a `Subclassification` whose `tk:specific` is the project element and whose `tk:general` is the reference IRI.
- The `ScaffoldRecord` usage on `Heater` is the subject of 57 triples, 42 of them with an IRI or blank node as object, including `tk:annotatedElement` to the package and `tk:metadataDefinition` to the reference's `ScaffoldRecord`. The template's name and version are `tk:value` literals of `LiteralString` elements, as decision [0013](0013-trace-metadata.md) records for trace keys.
- A requirement with no subject has a `subjectParameter`, and every requirement a `result`, that is the requirement itself in the toolkit's JSON, so `tk:subjectParameter` cannot tell whether a requirement has a subject ([zwelz3/weft#135](https://github.com/zwelz3/weft/issues/135)).
- `weft.configuration.read_configuration` refuses a table it does not know (`unknown tables`), so a project setting in `weft.toml` that a Weft without the guide does not know makes that Weft refuse the project's whole configuration.
- `validate` as [zwelz3/weft#130](https://github.com/zwelz3/weft/pull/130) builds it reports `"shape": null` for a result whose source shape is a blank property shape, such as the results of the profile's `RequirementVerificationCaseShape`, `RequirementDocumentationShape`, and `RequirementShortNameShape`. #130's author is changing that choice so that such a result names the IRI of the node shape that owns the property shape.

## Decision

Weft offers an optional MBSE guide extension in this repository: the module `weft.guide` in the `weft` package, behind the optional extra `weft[guide]`, started with `weft guide`, a subcommand of the existing `weft` console script. The subcommand imports the MCP SDK only when it runs and states the extra to install when it is missing, as `weft mcp` does (0017, choice 2). Every core feature works without the extra (AGENTS.md rule 1), and no core file format changes for it (choice 17). The one change to core is the start-up option `--guide` of `weft mcp` and `weft report`, which needs no extra, because the reference package is a file in the `weft` package (Amendment of decision 0017).

### Component

The guide is a second MCP server process that a harness connects to beside `weft mcp`. It runs locally over standard input and output, as 0017's service does, and it is a tier 0 feature (decision [0001](0001-git-is-the-record.md)). It is started on one project with the options `weft mcp` takes (`--root`, `--configuration`, `--sources`, `--profile`, `--library`), fixed for the life of the process, and always derives with the packaged reference package, so it takes no `--guide`. Decision 0017's tools and surfaces stay as written: `weft mcp` offers tools only, no prompts or resources, and no open query endpoint. The guide is a different server and offers its own surfaces (below).

### Surfaces

The guide's content is plain SysML v2 textual notation, Markdown, and Turtle files shipped in the package. Every surface reads those files, so the surfaces carry one content in several forms.

- **Tools** are the baseline, because every MCP-capable harness supports them. The tools are `list_templates`, `scaffold`, `guide`, `reference`, `process_steps`, and `next_steps`. The plan gives each tool's input and output.
- **Server instructions** carry a short orientation: what the guide offers, that a model starts from one scaffold, that edits go through 0017's capture tools, and that `next_steps` states what to do next.
- **MCP prompts and resources** mirror the guide topics, the reference elements, the templates, and the process steps, for clients that surface them (choices 1 and 2).

The guide makes no network request (AGENTS.md rule 9). It records no prompt and no tool argument (AGENTS.md rule 2). A recommendation it gives reaches the model only as an edit an agent or a person makes through the ordinary path, and the reasons for a modeling choice go into a decision record.

### The reference package

The reference package is one SysML v2 `library package`, `MbseReference`, shipped in the package, with two packages:

- `Architecture`, the reference architecture: system element, system of interest, subsystem, component, external entity, system context, interface port, system interface, function, operating states, function allocation, stakeholder need, system requirement, and system verification, each an abstract definition with no feature a project must redefine.
- `Process`, the process model: one `action def` per process step, the metadata `ProcessStep` and the enumeration `StepKind`, and `TechnicalProcess`, which composes the steps.

The package also defines the metadata `ScaffoldRecord` (choice 3). The plan gives the package's text.

The reference package has its own namespace, a third namespace Weft mints into besides the profile and the projection terms, which this record adds to decision 0009 (choice 4). Its elements are minted under that base by decision 0014's rule for an element owned by a library package. A template instantiates into the user's packages, which are minted under the project's base, and never into the reference base. A template Weft ships writes no `library package`, so no element of a project is minted under a base the project's configuration does not name.

The reference package's element names are a migration surface. A project's definitions specialize reference definitions, so renaming or moving a reference element changes the triples of every project that uses it (AGENTS.md rule 3). The package is versioned with the `weft` package, and a version that renames an element is a migration for its users. The reference package reaches a project's `check` and derivation as a packaged source, as the profile does (choice 5). The project holds no copy of it, and a recorded ref is derived with the installed version (Amendment of decision 0017).

### Templates and scaffold

A template is a directory with a manifest and SysML v2 files. The manifest gives the template's name, version, and summary, the files it writes, the root package it creates, and its parameters, each with the example value its files use. The files are valid textual notation as written, with the example values in place, so `check` accepts a template before anyone instantiates it. Instantiation applies one substitution rule (choice 7): a name that equals a parameter's example value, or that begins with it followed by an upper-case letter, a digit, or an underscore, has the example value replaced by the parameter's value. The rule applies to names in the textual notation and not to comments, documentation, strings, or quoted names. `scaffold` with `system = "Pump"` on the template whose example value is `Heater` writes `package Pump` with `PumpSystem` and `PumpContext`, and the result checks with no finding. Weft ships a minimal default template; a project can supply its own (below).

`scaffold` injects one starting template into a project already initialized in a SysML editor (choice 6). It is a distinct act with its own rules, because it creates a model's first files and does not edit a model.

- It refuses, writing nothing, when the template's root package, after substitution, already exists among the project's sources, or when any file it would write exists. The guide's shape file is the one exception: when a file is at `mbse/policy/guide-shapes.ttl` whose bytes equal the packaged shape file's, `scaffold` leaves it, lists it as kept, and writes the rest, and when the file there has other bytes, `scaffold` refuses.
- It writes only under the project root, into paths that are not symbolic links and lie under none, and it writes all its files or none, as 0017's `apply_transformation` does.
- It checks the instantiated text with sysml-toolkit's `check`, together with the project's existing sources and the packaged reference package, before it writes. A finding refuses the call, so a scaffold never leaves a project that does not check.
- It applies `ScaffoldRecord`, with both values, to the root package it writes (choice 3).
- It does not stage, commit, or push. The person or the harness commits the scaffold, so the commit that adds it is the auditable act, and the files it adds are reviewed in a pull request like any change (decision 0001).
- It edits no existing file, `weft.toml` included. Its output lists the configuration the project adds by hand: the start-up option `--guide` for `weft mcp` and `weft report`, the `shapes` pattern that selects the guide's shapes under choice 8, and, for each written file that the service's `--sources` patterns do not select, a pattern that would select it. A file no pattern selects is never read by `check`, `validate`, or `next_steps`.

Every definition a Weft template writes specializes a reference definition, so the pattern a project starts from is in the derived graph from its first commit. After the scaffold, the project's model is edited through 0017's capture tools and checked with `check` and `validate`. 0017's capture tools read tracked files only (its choice 6), so `check` lists the scaffolded files as `untracked` until they are added to the index.

### Process model

Each process step is an `action def` that carries its own criteria (choice 10):

- its `in` parameters are the work products the step reads, typed by reference definitions;
- its `out` parameters are the work products it produces;
- its `ProcessStep` metadata names the 15288 technical process the step belongs to, whether the step is that process or a technique within it (`StepKind`), its entry criteria, its exit criteria, and the intents that serve it;
- each criterion is the IRI of a SHACL node shape, written as a string; an entry criterion holds when its shape selects at least one focus node, and an exit criterion holds when its shape selects at least one focus node and no result is attributed to it;
- its technique is a guide topic that gives a pattern, a template, and a worked example that `check` accepts.

A step is therefore self-describing from the model: reading its `action def` gives its inputs, outputs, criteria, and intents. The criteria name shapes, and shapes do not name steps. A shape IRI is authored and stable, while a step's IRI is `{base}element/{elementId}` and moves with its source name (decision 0014). The derivation mirrors each criterion and intent as a `tk:value` literal and emits no link for it. A later projection term for a step's criteria is an object property to the shape (AGENTS.md rule 5) and a graph-contract increment.

A criterion selects work products by specialization of their reference definition (choice 11): a system requirement is a requirement usage typed by a specialization of `SystemRequirement`, a system of interest a specialization of `SystemOfInterest`, and so on for every reference definition. A model that no scaffold wrote takes part by declaring those specializations, which `reference` shows for each definition. Until it does, the entry criteria of its steps select nothing, and `next_steps` reports each step waiting.

### What next

"What next" is computed from the model (choice 12). `next_steps` takes a recorded ref, or nothing for the working tree, and validates it in process through the path 0017's `validate` uses: the same source selection with the packaged reference package added, derivation, version holon, and `validate_membrane`, with the project's policy shapes and the criteria shapes of the selected process. The criteria shapes are the guide's packaged shapes for the reference steps, added to the validation whether or not the project's policy selects them, and the project's own shapes for its own steps. When the project's policy already holds a shape with the same IRI, the policy's copy is used. A call therefore costs one derivation and one membrane validation, as a `validate` call does.

The guide reads the project's sources directly in these places, and nowhere else:

- `scaffold` reads the sources to find the template's root package and to check the instantiated text with them;
- `process_steps` and `next_steps` read the selected process's `action def`s and their `ProcessStep` metadata through sysml-toolkit, from the same sources the validation reads (the working tree's, or the ref's commit's);
- `next_steps` reads the sources through the validation path, as `validate` does;
- `list_templates` and `scaffold` read the project's template directories, and every tool reads the guide's settings file (choice 17).

Whether a step's criteria hold comes only from the validation's result. `next_steps` gives each step of the selected process one state:

- satisfied: every exit criterion holds;
- ready: every entry criterion holds and some exit criterion does not;
- waiting: some entry criterion does not hold and some exit criterion does not.

It recommends the ready steps, each with the failing results (shape, focus node, path, message). Process state is derived at each call from the model at the named ref or in the working tree, and is stored nowhere (AGENTS.md rule 1). An exit criterion with no focus node does not hold, so an empty model satisfies no step by a vacuous pass. A criterion whose shape the project deactivates (`sh:deactivated true`) is dropped from its step and listed as deactivated (choice 13), because holonic gives a deactivated shape no focus-node count and the criterion could otherwise never hold.

A result is attributed to a criterion when its `shape` is the criterion's node shape or one of the property shapes the node shape owns. Every node shape and property shape a criterion uses must be named by an IRI: `process_steps` and `next_steps` refuse a process with a criterion whose shape owns a blank property shape, and every guide shape is named. A result with `shape: null` therefore never belongs to a criterion. `next_steps` lists such results as unattributed and does not count them against any step. Under choice 15's option c no criterion of the default process is a profile shape, so `next_steps` does not depend on how `validate` reports a blank property shape.

`TechnicalProcess` orders the steps with successions. A succession records the usual order and is not a gate: `next_steps` orders its recommendations by the successions and never withholds a step whose entry criteria hold. Steps therefore iterate, and a step that an edit unsatisfies is recommended again.

In a first version, a step names the intents Weft ships that serve it, such as the verification task intent for verification. A later version may generate an intent from a step's definition, since a step's `in` parameters state the information the step needs. This record states that as a hypothesis for OQ17 and does not adopt it.

### Recommendations in `validate`

A project that wants the guide's shapes reported by `validate` as well, outside `next_steps`, opts in by adding the guide's shape file to its policy through the `shapes` patterns of its `weft.toml` (choice 8). Weft's existing `validate` (decision 0017) then reports each guide shape at its severity (choice 9), and each message names the reference element the shape concerns. The guide adds no query path into a user's model: it runs no SPARQL of its own and offers no query tool, and the model's state reaches it only through the validation path.

The guide's shapes state method, not metamodel. A shape never restates a well-formedness constraint the SysML v2 specification states in OCL, because those belong to sysml-toolkit (AGENTS.md rule 6). No guide shape is at Violation severity. Every property a guide shape requires is producible from SysML v2 textual notation through Weft's derivation, and a test asserts this, as AGENTS.md rule 7 requires of Violation-severity shapes. A guide shape that tests for a subject reads it through the requirement's `SubjectMembership`, not through `tk:subjectParameter` (#135).

The guide's shape file holds two kinds of shape: criteria, which a step names, and recommendations, which no step names. The plan lists which is which.

### Default process

The default process is minimal (choice 14). Its eight steps carry 15288 process names where the step is a whole 15288 process, and Weft's own names where the step is a technique within one:

| Step | 15288 technical process | Kind |
|---|---|---|
| Stakeholder needs and requirements definition | Stakeholder needs and requirements definition | Process |
| System requirements definition | System requirements definition | Process |
| Requirements breakdown | System requirements definition | Technique |
| Architecture definition (structure and interfaces) | Architecture definition | Process |
| Functional behavior definition | Architecture definition | Technique |
| State-based behavior definition | Architecture definition | Technique |
| Function allocation | Architecture definition | Technique |
| Verification (its definition in the model) | Verification | Process |

The plan gives each step. The guide includes no text of any standard and no proprietary method content (MagicGrid, for example). Its process names are names, and its descriptions are Weft's own (AGENTS.md rule 13).

### Stakeholder needs and the profile's verification shapes

Step 1 produces concern usages with declared short names, and the profile counts each one as a thread requirement. Each therefore draws the profile's `RequirementVerificationMethodShape` and `RequirementVerificationCaseShape` warnings, and `weft report` lists it as a matrix row and as an `unverified` gap row (and `untested` when its method is `test`). If the verification step's exit criteria were the profile's two shapes, the step could not be satisfied on a model that completes step 1 as the guide prescribes, because the guide validates stakeholder needs rather than verifying them. The verification step's exit criteria are therefore two guide shapes that state the profile's two conditions over system requirements only (choice 15, option c). The profile's warnings on stakeholder needs and their rows in `weft report` remain, and the guide's documentation states them as expected.

### A project's own process and templates

A project can replace both the default process and the default templates, and Weft's documentation shows how (Follow-up work). The guide ships no method beyond its minimal default, so a team that follows its own method states that method in its own packages.

- **Process.** A project's process is an `action def` in the project's sources. It either specializes `TechnicalProcess`, adding steps and successions and removing a step by redefining it with multiplicity `[0]`, or composes steps of its own without it (choice 16). Each of its steps is an `action def` with `ProcessStep` metadata whose criteria name shapes under the project's namespace, held in the project's policy files.
- **Templates.** A project's templates are directories in its checkout, in the format of Weft's templates. `list_templates` lists the packaged templates and the project's, and `scaffold` without a template name instantiates the project's default template.
- **Selection.** A project names its process, its template directories, and its default template in a settings file the guide owns, `weft-guide.toml`, beside `weft.toml` (choice 17). Weft's core configuration reader does not read it. For a recorded ref, the guide reads the file at the ref's commit, at the path the working tree's file has, and otherwise the working tree's, as decision 0010 (amended for W3) reads `weft.toml`. Without the file, the guide uses `TechnicalProcess` and the packaged default template.
- **Shapes.** A project removes a guide recommendation by declaring the shape `sh:deactivated true` in a policy file of its own, and adds recommendations as shapes under its own namespace. A project does not edit the guide's files it holds.

### Measurement

Guidance quality is measured, with the method of [zwelz3/weft#127](https://github.com/zwelz3/weft/issues/127) (choice 18). Agents receive authoring tasks and process tasks on a model in this repository. Arm A has `weft mcp`, `weft guide`, and the guide's shapes selected in the model's policy. Arm B has `weft mcp` only, on the same model without the guide's shapes selected, so arm B receives no guide recommendation through `validate`. After the runs, every result of both arms is scored by `next_steps`' criteria for the task's steps, by sysml-toolkit's `check`, and by a hand rubric. The parameters and the rubric are fixed and committed before the first run, and raw transcripts stay out of the repository (AGENTS.md rule 15).

### Demonstration

The demonstration of the workshop proposal is already one pass through the process: the capture of SVC-COMQUEUE-013 is system requirements definition, `validate`'s warning that it has no verification method is an exit criterion of verification, and the verification task intent with the development agent's tests is the technique of that step. The plan states an optional row for the proposal's fallback ladder. Because `next_steps` adds the criteria shapes to its own validation, the row needs no guide shape in the demonstration checkout's policy, so step 4's `validate` report is the same with the row as without it. The row runs `weft guide` on the live checkout, which derives with the packaged reference package, and leaves the demonstration's `weft mcp` without `--guide`. The row needs SVC-COMQUEUE-013 typed by `SystemRequirement` (choice 11), and the plan states how the row makes that edit without changing step 4's report or the captured ref. No level of the ladder depends on the row. This record does not edit the proposal or the paper ([zwelz3/weft#86](https://github.com/zwelz3/weft/pull/86)).

### Amendment of decision 0009

Decision 0009 states that Weft's own vocabulary (the profile and the projection terms) is the only namespace Weft itself mints into. This record adds a third: the guide's namespace, with the reference package's elements under its base and the guide's shapes under the same domain. Its domain moves with Weft's (zwelz3/weft#15). The reference package's base is configured in the configuration shipped beside it, as decision 0009 states for a library package (choice 5).

### Amendment of decision 0017

Decision 0017 starts `weft mcp` with the options `weft report` takes. This record adds one option to both commands, `--guide`, beside `--profile` (choice 5):

- `--guide` adds the reference package the Weft package ships to the sources, under the fixed source name `weft/guide/MbseReference.sysml`, and reads the package's base from the configuration shipped beside it, `weft/guide/weft.toml`, as `--profile` adds `weft/library/WeftProfile.sysml` and its base (decisions 0013 and 0014). The elements' identifiers are rooted in that fixed name, so a reference element has one identifier in every project.
- The packaged reference package is a source the Weft package ships. 0017's write scope refuses an `apply_transformation` that changes it, as it refuses one that changes the profile, and 0017's positions give it with `packaged: true`.
- A recorded ref is derived with the installed reference package and not a version at the ref's commit, as the profile is. A Weft version that renames a reference element therefore changes the derived graph of every ref of a project that uses it (AGENTS.md rule 3).
- A project whose definitions specialize reference definitions starts `weft mcp` and `weft report` with `--guide`. Without it, `check` reports the reference names as unresolved.
- `weft guide` always derives with the packaged reference package and takes no `--guide`.

0017's tools, their schemas, and its refusal of prompts, resources, and an open query endpoint are unchanged.

## Decisions for the maintainer

Each choice states the default this record takes and its alternative. The location is decided (above) and is not a choice. The maintainer accepted the record on 2026-12-09 with choice 5 at its alternative, choice 15 at its option c, and every other choice at its default. Choices 5 and 15 state what was decided and keep the options not taken.

1. **Surfaces.** Default: tools as the baseline, server instructions with a short orientation, and MCP prompts and resources that mirror the same files. Alternative: tools and server instructions only, which has one surface to test and leaves the content unreachable from a client's prompt or resource menu.
2. **Resource URIs.** Default: URIs of a scheme of the guide's own, `weft-guide:`, which name no host, are not IRIs Weft mints into a namespace, and appear in no graph. Alternative: `https://` URIs under the guide's namespace, which could later dereference, and which are then IRIs Weft mints under AGENTS.md rule 4 and the graph contract's naming.
3. **Scaffold provenance.** Default: the metadata `MbseReference::ScaffoldRecord`, restricted to `SysML::Package`, with the features `template` and `version`, applied to the root package the scaffold writes. The derivation mirrors the usage as it mirrors any metadata usage (57 triples on the worked example, among them `tk:annotatedElement` and `tk:metadataDefinition`), and adds no projection term and no graph-contract term. The template's identity is a string, so the argument that no link is emitted as a literal (AGENTS.md rule 5) rests on not treating the template as a link target. The toolkit does not require either value, so `scaffold` always writes both, and a guide recommendation reports a `ScaffoldRecord` without them. Alternative: a `TraceLinks` key under decision 0013, through a new feature emitted as `prov:wasDerivedFrom` to a template IRI and a `template` key kind. That treats the template as a link target and emits it as an object property, changes the profile and the graph contract (an additive increment), and requires every template, a project's included, to import `WeftProfile`.
4. **The reference namespace.** Default: the reference package is its own library package with its own base under Weft's domain, a draft `https://example.org/weft/guide/` that moves with zwelz3/weft#15, and the guide's shapes are under `https://example.org/weft/guide/shapes#`. This amends decision 0009 (above). Alternative: the reference package's elements under the profile's base (`https://example.org/weft/profile/`), which adds no namespace and no amendment of 0009's first sentence and ties the reference package's versions to the profile's.
5. **How the reference package reaches a project's check and derivation.** A project's definitions specialize reference definitions, so `check` and the derivation need the reference package among their sources.
   - Decided on 2026-12-09, the alternative this record first proposed: Weft passes the packaged reference package as a source with a fixed name, `weft/guide/MbseReference.sysml`, and its base from the file shipped beside it, as it passes the profile (decisions 0013 and 0014). The option is `--guide`, beside `--profile` on `weft report` and `weft mcp` (Amendment of decision 0017). The project holds no copy, 0017's write scope refuses edits to it as to the profile, no drift can occur, and decision 0009's placement of a library package's base holds. An old ref is derived with the installed version and not the version at its commit, as the profile is. The amendment adds one start-up option to decision 0017 and changes none of its tools.
   - Not taken, the default this record first proposed: `scaffold` writes a copy of the packaged reference package at `mbse/reference/MbseReference.sysml`, and the project's `weft.toml` names the guide's base. That leaves decision 0017 unchanged, makes the copy an ordinary source that `apply_transformation` and the agent's own tools can edit, requires a drift check against the SHA-256 of each released version so that an edited copy does not mint elements the guide never defined under the guide's base (AGENTS.md rule 4), and sets a library package's base in a project's configuration, against decision 0009.
6. **Scaffold scope.** Default: `scaffold` injects one starting template into an initialized model, and refuses when the template's root package, after substitution, already exists among the project's sources. Alternative: `scaffold` runs whenever none of its target files exists, so a project can add a template later, such as a subsystem's packages, with each run recording its own `ScaffoldRecord`. That makes templates a second way to add parts of a model after the first, which the direction does not describe.
7. **Template substitution.** Default: example values in names, replaced where a name equals the example value or begins with it followed by an upper-case letter, a digit, or an underscore, so template files check as written. Alternative: explicit placeholders, such as `{{system}}`, which make substitution exact and leave template files invalid textual notation until instantiated, so a template is checked only through an instantiation.
8. **Recommendations in `validate`.** Default: the project adds the guide's shape file, which `scaffold` copies into `mbse/policy/`, to its policy through its `shapes` patterns, so the shapes are tracked in git and each ref is validated with the shapes at its own commit (decision 0010, as amended for W3). Alternative: a `weft.toml` key that names packaged shape sets, which avoids the copy, validates every ref with the installed version, and changes Weft's core configuration format.
9. **Severity of the guide's shapes.** Default: Warning. `validate` gives each Warning result with its shape, focus node, and path, which `next_steps` needs, and `passed` stays true under Warning results (0017, choice 23). Alternative: Info, which leaves pyshacl's `conforms` unaffected and which `validate` gives only as holonic's formatted text (0017, choice 19), so `next_steps` cannot attribute an Info result to a criterion until holonic returns structured Info results (a holonic pull request under AGENTS.md rule 20).
10. **Process step representation.** Default: an `action def` per step with `in` and `out` parameters typed by reference definitions, and `ProcessStep` metadata that names its 15288 process, its kind, its entry and exit criteria as shape IRIs, and its intents; successions for the usual order. Alternative: criteria stated as SysML constraints or requirement usages owned by each step, which keeps the criteria in the authoring language and needs a derivation from those constraints to shapes that does not exist (the path OQ6 and OQ17 leave open).
11. **Selecting work products.** Default: every criterion selects by specialization of a reference definition, so one rule covers every step and a model takes part by declaring specializations. Alternative: selection by metaclass where the metaclass separates the work product (a requirement usage, a concern usage, a port definition, a state definition) and by specialization only where it does not (the system of interest among part definitions). A model that no scaffold wrote then draws more criteria without edits, at the cost of two rules and of counting every requirement usage, the profile's selection included, as a system requirement.
12. **What `next_steps` reads.** Default: a recorded ref or the working tree, validated in process through `validate`'s path with the criteria shapes added. Process state is then computed from the model at each call, and an agent does not need the guide's shapes in its project policy. Each call costs a membrane validation, about 70 to 83 s on the F Prime model until zwelz3/weft#90's rewrite of `ComponentBearerShape` lands. Alternative: the JSON report of a `validate` call, passed by the agent, which costs no second validation. The guide cannot tie that report to the current tree, because a working-tree report has `holon`, `commit`, and `configured_at` all `null`. A stale report, or one validated without the criteria shapes, then gives a wrong state.
13. **Deactivated criteria.** Default: a criterion whose shape the project deactivates is dropped from its step and listed as deactivated. Alternative: only recommendations may be deactivated, and `next_steps` refuses a project that deactivates a criterion, so every step keeps the criteria its definition names.
14. **Default process content.** Default: the eight steps of the table above, with 15288 names where a step is a process and Weft's names where it is a technique. Alternative: no default process, so every project writes its own; or every 15288 technical process from business or mission analysis to disposal, most of which a model at Weft's scope cannot exercise (AGENTS.md rule 8).
15. **Stakeholder needs and the profile's verification shapes.** The options, each with its effect on `validate`, on `weft report`, and on the verification step:
    - Decided on 2026-12-09, option c: the verification step's exit criteria are two guide shapes, `VerificationMethodExit` and `VerificationCaseExit`, that state the profile's two conditions over system requirements only, with `VerificationSubjectExit`. The step is satisfiable, follows choice 11's one rule, changes no core artifact, and does not depend on how `validate` reports a blank property shape. The profile's warnings on stakeholder needs and their `unverified` rows in `weft report` remain, and the guide's documentation states them as expected.
    - Not taken, option a: the profile exempts concern usages from `RequirementVerificationMethodShape` and `RequirementVerificationCaseShape`. The step is satisfiable, and the warnings leave every project's `validate`, the F Prime model's and the profile corpus's included. `weft report` still counts concerns as thread requirements and lists them as `unverified` unless the report's thread-requirement selection changes as well, which is a change to `proj:ThreadRequirement` and the graph contract.
    - Not taken, option b: step 1 records stakeholder needs with a construct the profile does not count as a thread requirement. A concern definition (`concern def`) is not selected, and a derivation connection cannot name it as an `#original` end (the toolkit reports `ReferenceSubsetting::referencedFeature must refer to a Feature`), so step 2 loses its trace to the needs.
    - Not taken, option d: the profile's two shapes stay the step's exit criteria, and the guide documents that the step cannot be satisfied on a model that completes step 1.
16. **How a project's process relates to the default.** Default: a project's process either specializes `TechnicalProcess` or composes its own steps, and the guide reads either through `ProcessStep` metadata and successions. Alternative: a project's process must specialize `TechnicalProcess`, which guarantees every project shares the default's steps and forces a team whose method differs to remove each default step by redefinition.
17. **How a project selects its process and templates.** Default: `weft-guide.toml`, a file the guide owns beside `weft.toml`, with `process`, `templates`, and `default-template`, as 0017's choice 16 places `sysmlint.json` beside `weft.toml`. Weft's core configuration reader is unchanged, so a Weft without the guide still reads the project's `weft.toml`. Alternative A: a `[guide]` table in `weft.toml`, which keeps one configuration file, changes the core reader, and makes every Weft that does not know the table refuse the project's whole configuration, core commands included. Alternative B: convention without configuration. The project's process is the one `action def` with `ProcessStep` metadata that no other step composes, its templates are the directories under `templates/`, and its default template is the one named `default`. That fails when a project has two candidate processes or keeps templates elsewhere.
18. **Measurement.** Default: the method of zwelz3/weft#127. Arm A has `weft mcp`, `weft guide`, and the guide's shapes in policy, and arm B has `weft mcp` only without them. Both arms do authoring and process tasks, and every result is scored afterwards by the criteria, `check`, and a fixed hand rubric. Alternative: criteria and `check` only, which needs no person to score and does not measure whether the result is a sensible model.

## Consequences

`weft[guide]` brings no distribution that `weft[mcp]` does not, because the guide uses the MCP SDK decision 0017 reviewed for license compatibility (AGENTS.md rule 13). The extra and its subcommand are added to `pyproject.toml` and `pixi.toml` by the pull request that builds them.

A project that uses the guide installs Weft. The maintainer's other projects therefore take Weft's dependencies when they use the guide, and use the guide's process only through Weft's derivation and validation path.

Weft's corpus dogfoods the whole extension (AGENTS.md rule 8):

- A model in this repository is scaffolded from the packaged default template, is derived with `--guide`, and selects the guide's shapes through its `shapes` patterns. A test asserts that every packaged template, instantiated with its example values and with other values, checks, and that every reference element is specialized or used by a model in the corpus.
- A test asserts that every guide shape has a focus node in the corpus and that every property a guide shape requires is producible from textual notation (AGENTS.md rule 7's reasoning).
- Every default process step is exercised by a model in each of the three states `next_steps` gives, so a test drives `next_steps` to satisfied, ready, and waiting for each step, and a test covers a deactivated criterion and an unattributed result.
- A model in the corpus selects a project process and a project template through `weft-guide.toml`, and a test scaffolds the project template as the default.
- A test asserts that every intent a step names is an intent Weft ships.
- Every tool, prompt, and resource is driven by a test through the MCP SDK's in-process client, as 0017's tools are.

[docs/SPEC.md](../SPEC.md) gains requirements for the guide's tools, the scaffold's rules, the template format, `weft-guide.toml`, and `--guide`, with acceptance criteria, before the build starts.

Decision 0017 gains one start-up option, `--guide`, on `weft mcp` and `weft report` (Amendment of decision 0017). `weft mcp` offers the same tools and schemas, and offers no prompts or resources.

Weft's graph contract is unchanged. The reference package's elements are minted by decision 0014's existing rule, `ScaffoldRecord` and `ProcessStep` usages are mirrored by the existing derivation, and no projection term is added. Decisions 0009 and 0017 are amended as stated above.

A project whose policy selects the guide's shapes sees more Warning results from `validate`, each naming a reference element, and `passed` is unaffected by them. Each guide shape targets nodes, so those nodes no longer count as untargeted: opting in lowers `validate`'s `untargeted` count and can change `health`, which narrows the signal OQ6 relies on to the types no profile, project, or guide shape targets. A project that does not opt in keeps its `validate` output unchanged and still gets `next_steps`, whose own validation adds the criteria shapes. `validate`'s cost grows with the guide's shapes, and the guide's shapes use property paths and not `sh:sparql` constraints where a path expresses the condition, because 0017 measured nearly all of `validate`'s time in two such constraints.

Every guided model keeps the profile's verification warnings on its stakeholder needs, and their `unverified` rows (and `untested` rows when the method is `test`) in `weft report` (choice 15).

The talk's thesis does not depend on the guide. The demonstration row is optional, and a level of the fallback ladder that omits it loses nothing it claims.

OQ17 stays open. Its entry gains the hypothesis that a step's definition could generate an intent.

## Follow-up work

- SPEC requirements for the guide, then a build issue for the reference package, `--guide`, the template format, the default template, and `scaffold`, with the worked example of the plan as its corpus.
- A build issue for the guide's shapes, `weft-guide.toml`, `process_steps`, and `next_steps`, which waits on `validate` ([zwelz3/weft#90](https://github.com/zwelz3/weft/issues/90), built by #130) and, for the verification intents, on [zwelz3/weft#40](https://github.com/zwelz3/weft/issues/40).
- [zwelz3/weft#135](https://github.com/zwelz3/weft/issues/135): the toolkit patch that stops `subjectParameter` and `result` from naming the requirement itself.
- User documentation, outlined in the plan: a guide to modeling a team's own process steps, and a guide to authoring templates and setting one as the project's default. This is follow-on work and not part of the talk; the coordinating session files it as an issue after this record is reviewed.
- A measurement issue in the form of zwelz3/weft#127, whose parameters the maintainer fixes before the first run.
- The demonstration row, which the orchestrating session carries to zwelz3/weft#86.

## Alternatives considered

A split location. A generic MBSE guide depending only on sysml-toolkit and the MCP SDK would live in its own repository, as decision 0015 places the Flexo mirror in [zwelz3/flexo-weft](https://github.com/zwelz3/flexo-weft), and a thin Weft integration would hold the guide's shapes as data run by `validate`. It would make the guide usable on a project without Weft, at the cost of a second repository, a second build of sysml-toolkit's bindings that cannot share a Python environment with Weft's, a pinned copy of the reference package in Weft's corpus (AGENTS.md rule 12), and a `next_steps` that needs Weft anyway. Rejected by the maintainer on 2026-12-09, who placed the extension within Weft.

Amending decision 0017 to add the guide's tools, prompts, and resources to `weft mcp`. Rejected by the maintainer's direction: 0017 offers tools only, no prompts or resources, and no open query endpoint, and the guide is optional where `weft mcp` is Weft's core service. A second server leaves 0017 true as written and lets a harness connect the guide only when a project wants it.

Provider skill files (`CLAUDE.md`, `SKILL.md`, or another harness's equivalent). Rejected because each works with one harness, and the maintainer requires the guide to work with other harnesses and agents. MCP tools, server instructions, prompts, and resources reach every MCP-capable harness from one set of files.

An open query endpoint for recommendations, a tool that runs SPARQL or a toolkit query over the user's model. Rejected because decisions 0010 and 0017 rule out an open endpoint in favor of intents and shapes. A shape run through the validation path states a recommendation as a checkable condition that the project reviews and can deactivate, and a query tool would let a recommendation depend on whatever the agent asks.

Storing process state outside the model, in a file, a database, or the guide's memory. Rejected because git is the record (AGENTS.md rule 1). A stored state drifts from the model whenever someone edits the model without the guide, while a state computed by validating the model at each call cannot drift.

Criteria shapes that name their step, rather than steps that name their criteria. This was the first draft of this record. Rejected because the step's IRI is minted from its `elementId`, which moves when the step's file is renamed or moved (decision 0014), so a team's shapes would hard-code identifiers, and because a step's definition would not show its own criteria.

General from-scratch authoring, in which the guide writes models in response to a description. Rejected because a model's first files are a template instantiated once, and every later change is an edit that 0017's capture tools, `check`, and review already govern. A guide that authored models would be a second editing path with weaker rules, and the prompt that drove it would not be kept (AGENTS.md rule 2).

Shipping standard or method text, such as clauses of ISO/IEC/IEEE 15288 or a proprietary method's steps. Rejected because neither is licensed for redistribution under Apache-2.0 (AGENTS.md rule 13), and the maintainer keeps proprietary method content out. The guide uses the standard's process names and writes its own descriptions, and a team that follows another method models it as its own process.
