# 0018. An optional MBSE guide extension gives agents a reference package, scaffolds, and a process model

- Status: proposed
- Date: 2026-12-09
- Precedent: [0015](0015-flexo-mirror-extension.md), which makes the Flexo MMS mirror an optional extension outside Weft's core
- Leaves unchanged: [0017](0017-mcp-service.md) under every default below (choice 4 states the one alternative that would amend it)
- Plan: [docs/plans/guide-extension.md](../plans/guide-extension.md)

## Context

Decision [0017](0017-mcp-service.md) gives an agent tools to edit SysML v2 text until sysml-toolkit's checks and the project's policy shapes pass, and tools to run an intent on a recorded ref. The tools state what a model is allowed to be. They state nothing about how a model is built: which elements a system model usually has, in what order a systems engineer defines them, and what a finished requirement breakdown, interface definition, action flow, or state machine looks like. An agent that receives only 0017's tools writes SysML that passes the checks and follows no method.

The maintainer stated on 2026-12-08 that adoption depends on how well the service trains an agent through the context it receives. The maintainer asked for an extension that gives agents basic MBSE knowledge for authoring, editing, and refactoring models and for the process of systems engineering, including recommendations. The maintainer named the process half the more important one, because many people can use an agent to produce a model and few know the order in which to define requirements, break them down, define interfaces, and write action flows or state machines. The process half aligns with intents (decision [0010](0010-model-holon.md), OQ17), which state what one process needs from the model.

The maintainer set these constraints in the same direction:

- The extension is optional. Weft's core does not need it, and it does not amend decision 0017. Decision [0015](0015-flexo-mirror-extension.md), which keeps the Flexo mirror out of Weft's package, is the precedent for an optional extension.
- Creating a model is instantiating a template. A scaffold is injected once into a project already initialized in a SysML editor, as a forge template is, and later edits go through 0017's capture tools and `check`. The scaffold follows its own rules, because it creates files rather than editing a model.
- A small, abstract, generic reference package in SysML v2 covers the process model and a reference architecture, and Weft's derivation makes it queryable as RDF.
- The extension works with any MCP-capable harness and agent, so it ships no provider-specific file (no `CLAUDE.md`, no `SKILL.md`).
- The first user is the maintainer, on Weft and on other projects.
- A demonstration at the OpenMBEE Workshop 2027 is a stretch goal and not a requirement. It is shown as an incentive for MBSE-driven agentic processes, separate from the talk's thesis on RDF graph-based model-driven development.

On 2026-12-09 the maintainer decided that the extension lives within Weft, as one optional extra of this repository, and not in a repository of its own. The maintainer also directed that proprietary method content stays out of the extension, and that Weft's documentation show a team how to model its own process and supply its own templates, including how to make its own templates the ones `scaffold` injects by default.

The facts below were established on 2026-12-09 against the sysml-toolkit bindings built from `c8d256b` with the patch series of `toolkit/patches/`, the standard library at `de1070a`, and Weft at `80492b7`.

- `sysmlv2.check` accepts the reference package sketched in the plan, as a `library package` with an architecture package and a process package, together with a worked example in five project packages, with no finding. The example specializes every reference definition, applies the scaffold record to its root package, and removes a reference process step by redefining it with multiplicity `[0]`.
- `sysmlv2.check` reports `validateMetadataFeatureAnnotatedElement` when the scaffold record, restricted to `SysML::Package`, is applied to a part definition, and `validateMetadataFeatureBody` when its body names a feature the definition does not have.
- `decide`, `allocation`, and `verification` are keywords of the textual notation, so a usage named after a step (`action allocation : AllocateFunctions;`) does not parse.
- `weft.toolkit.export_texts` and `weft.normative.derive`, given the reference package as one source and a configuration that names a base for the library package `MbseReference`, minted 703 subjects under that base and 652 under the project's base (decision [0014](0014-library-package-element-bases.md)). The project's `Heater::HeaterSystem` reached the reference's `SystemOfInterest` through a `Subclassification` whose `tk:specific` is the project element and whose `tk:general` is the reference IRI. The scaffold record's two values appeared in the normative graph only as `tk:value` literals of the toolkit's `LiteralString` elements, as decision [0013](0013-trace-metadata.md) records for trace keys.
- `weft.configuration.read_configuration` refuses a table it does not know (`unknown tables`), so a project setting for the guide is a change to Weft's configuration reader.

## Decision

Weft offers an optional MBSE guide extension in this repository: the module `weft.guide` in the `weft` package, behind the optional extra `weft[guide]`, started with `weft guide`, a subcommand of the existing `weft` console script. The subcommand imports the MCP SDK only when it runs and states the extra to install when it is missing, as `weft mcp` does (0017, choice 2). Every core feature works without the extra (AGENTS.md rule 1).

### Component

The guide is a second MCP server process that a harness connects to beside `weft mcp`. It runs locally over standard input and output, as 0017's service does, and it is a tier 0 feature (decision [0001](0001-git-is-the-record.md)). It is started on one project with the options `weft mcp` takes (`--root`, `--configuration`, `--sources`, `--profile`, `--library`), fixed for the life of the process. Decision 0017 stays true as written: `weft mcp` offers tools only, no prompts or resources, and no open query endpoint. The guide is a different server and offers its own surfaces (below).

### Surfaces

The guide's content is plain SysML v2 textual notation and Markdown files shipped in the package. Every surface reads those files, so the surfaces carry one content in several forms.

- **Tools** are the baseline, because every MCP-capable harness supports them. The tools are `list_templates`, `scaffold`, `guide`, `reference`, `process_steps`, and `next_steps`. The plan gives each tool's input and output.
- **Server instructions** carry a short orientation: what the guide offers, that a model starts from a scaffold, that edits go through 0017's capture tools, and that `next_steps` reads a `validate` report.
- **MCP prompts and resources** mirror the guide topics, the reference elements, the templates, and the process steps, for clients that surface them. A client that offers neither loses nothing the tools do not give.

The guide makes no network request (AGENTS.md rule 9). It records no prompt and no tool argument (AGENTS.md rule 2). A recommendation it gives reaches the model only as an edit an agent or a person makes through the ordinary path, and the reasons for a modeling choice go into a decision record.

### The reference package

The reference package is one SysML v2 `library package`, `MbseReference`, shipped in the package, with two packages:

- `Architecture`, the reference architecture: system element, system of interest, subsystem, component, external entity, system context, interface port, system interface, function, operating states, function allocation, stakeholder need, system requirement, and system verification, each an abstract definition with no feature a project must redefine.
- `Process`, the process model: one `action def` per process step, and `TechnicalProcess`, which composes the steps.

The package also defines the metadata `ScaffoldRecord` (choice 2) and `ProcessStep`, which names the ISO/IEC/IEEE 15288 technical process a step belongs to. The plan gives the package's text.

The reference package has its own namespace, which Weft controls (AGENTS.md rule 4, choice 3). Its elements are minted under that base by decision 0014's rule for an element owned by a library package. A template instantiates into the user's packages, which are minted under the project's base, and never into the reference base. A template Weft ships writes no `library package`, so no element of a project is minted under a base the project's configuration does not name.

The reference package's element names are a migration surface. A project's definitions specialize reference definitions, so renaming or moving a reference element changes the triples of every project that uses it (AGENTS.md rule 3). The package is versioned with the `weft` package, and a version that renames an element is a migration for its users.

### Templates and scaffold

A template is a directory with a manifest and SysML v2 files. The manifest gives the template's name, version, and summary, the files it writes, and its parameters, each with the example value its files use. The files are valid textual notation as written, with the example values in place, so `check` accepts a template before anyone instantiates it. Instantiation replaces each example value with the parameter's value where it occurs as a whole name. Weft ships a minimal default template; a project can supply its own (below).

`scaffold` instantiates one template into a project. It is a distinct act with its own rules, because it creates a model's first files and does not edit a model.

- It creates new files only. When any file it would write exists, it writes nothing and returns an error that names the file.
- It writes only under the project root, into paths that are not symbolic links and lie under none, and it writes all its files or none, as 0017's `apply_transformation` does.
- It checks the instantiated text with sysml-toolkit's `check`, together with the project's existing sources and the reference package, before it writes. A finding refuses the call, so a scaffold never leaves a project that does not check.
- It records the template's identity and version on the root package it writes, with `ScaffoldRecord` (choice 2).
- It does not stage, commit, or push. The person or the harness commits the scaffold, so the commit that adds it is the auditable act, and the files it adds are reviewed in a pull request like any change (decision 0001).
- It edits no existing file, `weft.toml` included. Its output lists the configuration the project adds by hand: the base of the reference package and the `shapes` pattern that selects the guide's shapes.

Every definition a Weft template writes specializes a reference definition, so the pattern a project starts from is in the derived graph from its first commit. After the scaffold, the project's model is edited through 0017's capture tools and checked with `check` and `validate`. 0017's capture tools read tracked files only (its choice 6), so `check` lists the scaffolded files as `untracked` until they are added to the index.

### Recommendations

A recommendation is a SHACL shape the guide ships as data. A project opts in by adding the guide's shape file to its policy, through the `shapes` patterns of its `weft.toml` (choice 5). Weft's existing `validate` (decision 0017) then reports each recommendation at its severity (choice 6), and each message names the reference element the recommendation concerns. The guide adds no query path into a user's model: it runs no SPARQL and offers no query tool, and a recommendation reaches the model only through `validate`.

The guide's shapes state method, not metamodel. A shape never restates a well-formedness constraint the SysML v2 specification states in OCL, because those belong to sysml-toolkit (AGENTS.md rule 6). No guide shape is at Violation severity. Every property a guide shape requires is producible from SysML v2 textual notation through Weft's derivation, and a test asserts this, as AGENTS.md rule 7 requires of Violation-severity shapes.

Every guide shape, node or property, is named by an IRI under the guide's namespace, so a `validate` result names the shape that produced it.

### Process model

Each process step is an `action def` (choice 7):

- its `in` parameters are the work products the step reads, typed by reference definitions;
- its `out` parameters are the work products it produces;
- its entry criteria are shapes whose targets select the step's inputs; a criterion holds when its shape selects at least one focus node;
- its exit criteria are shapes over the step's outputs; a criterion holds when its shape selects at least one focus node and reports no result;
- its technique is a guide topic that gives a pattern, a template, and a worked example that `check` accepts.

A criterion shape names the step it serves, so the link runs from the shape to the IRI of the step's `action def`. A step's criteria select by metaclass where the metaclass identifies the work product (a requirement usage, a concern usage, a port definition, a state definition), and by specialization of a reference definition where it does not (the system of interest among part definitions). A model that no scaffold wrote therefore still draws the criteria a metaclass selects.

"What next" is computed and not tracked. `next_steps` takes the report 0017's `validate` returns (choice 8) and gives each step of the project's process one state:

- satisfied: every exit criterion holds;
- ready: every entry criterion holds and some exit criterion does not;
- waiting: some entry criterion does not hold and some exit criterion does not.

It recommends the ready steps, each with the failing shapes and the focus nodes they name. Process state is derived from the model in git at each call and is stored nowhere else (AGENTS.md rule 1). An exit criterion with no focus node does not hold, so an empty model satisfies no step by a vacuous pass.

`TechnicalProcess` orders the steps with successions. A succession records the usual order and is not a gate: `next_steps` orders its recommendations by the successions and never withholds a step whose entry criteria hold. Steps therefore iterate, and a step that an edit unsatisfies is recommended again.

In a first version, a step names the intents Weft ships that serve it, such as the verification task intent for verification definition. That link is data beside the shapes. A later version may generate an intent from a step's definition, since a step's `in` parameters state the information the step needs. This record states that as a hypothesis for OQ17 and does not adopt it.

### Default process

The default process is minimal and uses the names of the ISO/IEC/IEEE 15288 technical processes, in Weft's own wording (choice 9). Its eight steps are stakeholder needs definition, system requirements definition, requirements breakdown, logical architecture and interface definition, functional behavior definition, state-based behavior definition, function allocation, and verification definition. The plan gives each step. The guide includes no text of any standard and no proprietary method content (MagicGrid, for example), and its process names are names, not quotations (AGENTS.md rule 13).

### A project's own process and templates

A project can replace both the default process and the default templates, and Weft's documentation shows how (Follow-up work). The guide ships no method beyond its minimal default, so a team that follows its own method states that method in its own packages.

- **Process.** A project's process is an `action def` in the project's sources. It either specializes `TechnicalProcess`, adding steps and successions and removing a step by redefining it with multiplicity `[0]`, or composes steps of its own without it (choice 10). Each of its steps is an `action def` with `ProcessStep` metadata, and the project's own criteria are shapes under the project's namespace that name its steps' IRIs. `process_steps` and `next_steps` read the selected process.
- **Templates.** A project's templates are directories in its checkout, in the format of Weft's templates. `list_templates` lists the packaged templates and the project's, and `scaffold` without a template name instantiates the project's default template.
- **Selection.** A project names its process, its template directories, and its default template in its `weft.toml` (choice 11). Without the setting, the guide uses `TechnicalProcess` and the packaged default template.
- **Shapes.** A project removes a guide recommendation by declaring the shape `sh:deactivated true` in a policy file of its own, and adds recommendations as shapes under its own namespace. A project does not edit the guide's files it holds.

### Measurement

Guidance quality is measured, with the method of [zwelz3/weft#127](https://github.com/zwelz3/weft/issues/127) (choice 12). Agents receive authoring tasks and process tasks on a model in this repository, with `weft mcp` alone and with `weft mcp` and `weft guide`. Each run is scored by the exit criteria of the step the task concerns, by sysml-toolkit's `check`, and by a hand rubric. The parameters and the rubric are fixed and committed before the first run, and raw transcripts stay out of the repository (AGENTS.md rule 15). The plan states the tasks and the scores.

### Demonstration

The demonstration of the workshop proposal is already one pass through the process: the capture of SVC-COMQUEUE-013 is system requirements definition, `validate`'s warning that it has no verification method is an exit criterion of verification definition, and the verification task intent with the development agent's tests is the technique of that step. The plan states an optional row for the proposal's fallback ladder that shows `next_steps` naming those steps on the same pipeline. No level of the ladder depends on the row. This record does not edit the proposal or the paper ([zwelz3/weft#86](https://github.com/zwelz3/weft/pull/86)).

## Decisions for the maintainer

Each choice states the default this record takes and its alternative. The location is decided (above) and is not a choice.

1. **Surfaces.** Default: tools as the baseline, server instructions with a short orientation, and MCP prompts and resources that mirror the same files. Alternative: tools and server instructions only, which has one surface to test and leaves the content unreachable from a client's prompt or resource menu.
2. **Scaffold provenance.** Default: the metadata `MbseReference::ScaffoldRecord`, restricted to `SysML::Package`, with the features `template` and `version`, applied to the root package the scaffold writes. The toolkit rejects it on any other element, and Weft's derivation emits no triple for it beyond the normative graph's literals, so it changes no graph-contract term and emits no link as a literal (AGENTS.md rule 5). Alternative: a `TraceLinks` key under decision 0013, through a new feature emitted as `prov:wasDerivedFrom` to a template IRI and a `template` key kind. That emits the provenance as an object property, changes the profile and the graph contract (an additive increment), and requires every template, a project's included, to import `WeftProfile`.
3. **The reference namespace.** Default: the reference package is its own library package with its own base under Weft's own vocabulary domain, configured in the file shipped beside it (a draft, `https://example.org/weft/guide/`, which moves with [zwelz3/weft#15](https://github.com/zwelz3/weft/issues/15)). Alternative: the reference package's elements under the profile's base (`https://example.org/weft/profile/`), which needs no new base and ties the reference package's versions to the profile's.
4. **How the reference package reaches Weft's derivation.** A project's definitions specialize reference definitions, so `check` and the derivation need the reference package among their sources. Default: the scaffold writes a copy of the packaged reference package at a fixed path under the project root (`mbse/reference/MbseReference.sysml`), so it has the same source name, and its elements the same identifiers, in every project, and the project's `weft.toml` names the guide's base for it, as `models/fprime-comccsds/weft.toml` names the bases of the library packages that model keeps. Decision 0017 and Weft's options stay as they are. A copy that differs from the packaged version would mint, under the guide's base, elements the guide never defined (AGENTS.md rule 4), so `next_steps` reports whether the copy matches the version its scaffold record names, and a test asserts that the corpus's copy matches the packaged one. Alternative: Weft passes the reference package as a packaged source with a fixed name and its base file, as it passes the profile (decisions 0013 and 0014), through an option beside `--profile` on `weft report` and `weft mcp`. That keeps the copy out of every checkout, derives an old ref with the installed version rather than its commit's, and amends decision 0017's list of start-up options by one option without changing its tools.
5. **Recommendations as opt-in shapes.** Default: the project copies the guide's shape file into its policy directory, where its `shapes` patterns select it, so the shapes are tracked in git and each ref is validated with the shapes at its own commit (decision 0010, as amended for W3). Alternative: a `weft.toml` key that names packaged shape sets, which avoids the copy and validates every ref with the installed version.
6. **Severity of the guide's shapes.** Default: Warning. 0017's `validate` gives each Warning result with its shape IRI, focus node, and path, which `next_steps` needs, and `passed` stays true under Warning results (0017, choice 23). Alternative: Info, which leaves pyshacl's `conforms` unaffected and which `validate` gives only as holonic's formatted text (0017, choice 19), so `next_steps` cannot name the failing shape until holonic returns structured Info results (a holonic pull request under AGENTS.md rule 20).
7. **Process step representation.** Default: an `action def` per step with `in` and `out` parameters typed by reference definitions and `ProcessStep` metadata naming its 15288 process; criteria as shapes that name the step's IRI; successions for the usual order. Alternative: criteria stated inside the SysML, as constraints or requirement usages owned by each step, which keeps the whole process in one language and needs a derivation from those constraints to shapes that does not exist (the path OQ6 and OQ17 leave open).
8. **What `next_steps` reads.** Default: the JSON report 0017's `validate` returns, passed by the agent, so the guide reads model state only through `validate` and an agent that has just run `validate` does not pay for a second membrane validation. Alternative: a ref, with the guide calling `weft.service.validate` in process, which saves the agent one call and runs the validation again.
9. **Default process content.** Default: the eight steps above, named after 15288's stakeholder needs and requirements definition, system requirements definition, system architecture definition, and verification processes. Alternative: no default process, so every project writes its own; or every 15288 technical process from business or mission analysis to disposal, most of which a model at Weft's scope cannot exercise (AGENTS.md rule 8).
10. **How a project's process relates to the default.** Default: a project's process either specializes `TechnicalProcess` or composes its own steps, and the guide reads either through `ProcessStep` metadata and successions. Alternative: a project's process must specialize `TechnicalProcess`, which guarantees every project shares the default's steps and forces a team whose method differs to remove each default step by redefinition.
11. **How a project selects its process and templates.** Default: a `[guide]` table in the project's `weft.toml` with `process` (the qualified name of the project's process `action def`), `templates` (patterns, relative to the top level of the repository, that select the project's template directories), and `default-template` (the template `scaffold` uses when no name is given). The table is a change to Weft's configuration reader, which refuses unknown tables, and each ref is read with its own commit's table (decision 0010, as amended for W3). Alternative: convention without configuration: the project's process is the one `action def` in its sources with `ProcessStep` metadata that no other step composes, its templates are the directories under a fixed `templates/` directory, and its default template is the one named `default`. That needs no configuration change and fails when a project has two candidate processes or keeps templates elsewhere.
12. **Measurement.** Default: the method of zwelz3/weft#127, with two arms (`weft mcp` alone; `weft mcp` and `weft guide`), authoring and process tasks, and scores by exit criteria, `check`, and a fixed hand rubric. Alternative: exit criteria and `check` only, which needs no person to score and does not measure whether the result is a sensible model.
13. **Scaffold scope.** Default: `scaffold` runs whenever none of its target files exists, so a project can add a template later, such as a subsystem's packages, and each run records its own `ScaffoldRecord` on the root package it writes. Alternative: one scaffold per project, refused when any `ScaffoldRecord` exists among its sources.

## Consequences

`weft[guide]` brings no distribution that `weft[mcp]` does not, because the guide uses the MCP SDK decision 0017 reviewed for license compatibility (AGENTS.md rule 13). The extra and its subcommand are added to `pyproject.toml` and `pixi.toml` by the pull request that builds them.

A project that uses the guide installs Weft. The maintainer's other projects therefore take Weft's dependencies when they use the guide, and use the guide's process and recommendations only through Weft's derivation and `validate`.

Weft's corpus dogfoods the whole extension (AGENTS.md rule 8):

- A model in this repository is scaffolded from the packaged default template, holds the copy of the reference package and of the guide's shape file, and selects the shapes through its `shapes` patterns. A test asserts that every packaged template is instantiated and checked, and that every reference element is specialized or used by a model in the corpus.
- A test asserts that every guide shape has a focus node in the corpus and that every property a guide shape requires is producible from textual notation (AGENTS.md rule 7's reasoning).
- Every default process step is exercised by a model in each of the three states `next_steps` gives, so a test drives `next_steps` to satisfied, ready, and waiting for each step.
- A model in the corpus selects a project process and a project template through the `[guide]` table (choice 11), and a test scaffolds the project template as the default.
- A test asserts that every step-to-intent link names an intent Weft ships.
- Every tool, prompt, and resource is driven by a test through the MCP SDK's in-process client, as 0017's tools are.

[docs/SPEC.md](../SPEC.md) gains requirements for the guide's tools, the scaffold's write rules, and the `[guide]` table, with acceptance criteria, before the build starts.

Decision 0017 is unchanged under every default. `weft mcp` offers the same tools, schemas, and options, and offers no prompts or resources.

Weft's graph contract is unchanged under every default. The reference package's elements are minted by decision 0014's existing rule, the scaffold record is mirrored as literals by the existing derivation, and no projection term is added. A later projection term for the scaffold record or for a step's work products is an object property (AGENTS.md rule 5) and a graph-contract increment. The configuration format gains the `[guide]` table under choice 11's default, which is an API change and not a graph-contract change.

A project that opts in sees more Warning results from `validate`, each naming a reference element. `passed` is unaffected by them. `validate`'s cost grows with the guide's shapes, and the guide's shapes use property paths and not `sh:sparql` constraints where a path expresses the condition, because 0017 measured nearly all of `validate`'s time in two such constraints.

Under the profile's shapes, a stakeholder need written as a concern usage is a thread requirement, so it draws the profile's verification method and verification case warnings, while the guide's process verifies system requirements and not stakeholder needs. The plan states this interaction and leaves its resolution to the maintainer.

The talk's thesis does not depend on the guide. The demonstration row is optional, and a level of the fallback ladder that omits it loses nothing it claims.

OQ17 stays open. Its entry gains the hypothesis that a step's definition could generate an intent.

## Follow-up work

- The maintainer answers the numbered choices.
- SPEC requirements for the guide, then a build issue for the reference package, the default template, the template format, and `scaffold`, with the worked example of the plan as its corpus.
- A build issue for the guide's shapes, the step-to-intent links, the `[guide]` table, `process_steps`, and `next_steps`, which waits on `validate` ([zwelz3/weft#90](https://github.com/zwelz3/weft/issues/90)) and, for the intent links, on [zwelz3/weft#40](https://github.com/zwelz3/weft/issues/40).
- User documentation, outlined in the plan: a guide to modeling a team's own process steps, and a guide to authoring templates and setting one as the project's default. This is follow-on work and not part of the talk; the coordinating session files it as an issue after this record is reviewed.
- A measurement issue in the form of zwelz3/weft#127, whose parameters the maintainer fixes before the first run.
- The demonstration row, which the orchestrating session carries to zwelz3/weft#86.

## Alternatives considered

A split location. A generic MBSE guide depending only on sysml-toolkit and the MCP SDK would live in its own repository, as decision 0015 places the Flexo mirror in [zwelz3/flexo-weft](https://github.com/zwelz3/flexo-weft), and a thin Weft integration would hold the recommendation shapes as data run by `validate`. It would make the guide usable on a project without Weft, at the cost of a second repository, a second build of sysml-toolkit's bindings that cannot share a Python environment with Weft's, a pinned copy of the reference package in Weft's corpus (AGENTS.md rule 12), and a `next_steps` that needs Weft anyway. Rejected by the maintainer on 2026-12-09, who placed the extension within Weft.

Amending decision 0017 to add the guide's tools, prompts, and resources to `weft mcp`. Rejected by the maintainer's direction: 0017 offers tools only, no prompts or resources, and no open query endpoint, and the guide is optional where `weft mcp` is Weft's core service. A second server leaves 0017 true as written and lets a harness connect the guide only when a project wants it.

Provider skill files (`CLAUDE.md`, `SKILL.md`, or another harness's equivalent). Rejected because each works with one harness, and the maintainer requires the guide to work with other harnesses and agents. MCP tools, server instructions, prompts, and resources reach every MCP-capable harness from one set of files.

An open query endpoint for recommendations, a tool that runs SPARQL or a toolkit query over the user's model. Rejected because decisions 0010 and 0017 rule out an open endpoint in favor of intents and shapes. A shape run by `validate` states a recommendation as a checkable condition that the project reviews and can deactivate, and a query tool would let a recommendation depend on whatever the agent asks.

Storing process state outside the model, in a file, a database, or the guide's memory. Rejected because git is the record (AGENTS.md rule 1). A stored state drifts from the model whenever someone edits the model without the guide, while a state derived from `validate` at each call cannot drift.

General from-scratch authoring, in which the guide writes models in response to a description. Rejected because a model's first files are a template instantiated once, and every later change is an edit that 0017's capture tools, `check`, and review already govern. A guide that authored models would be a second editing path with weaker rules, and the prompt that drove it would not be kept (AGENTS.md rule 2).

Shipping standard or method text, such as clauses of ISO/IEC/IEEE 15288 or a proprietary method's steps. Rejected because neither is licensed for redistribution under Apache-2.0 (AGENTS.md rule 13), and the maintainer keeps proprietary method content out. The guide uses the standard's process names and writes its own descriptions, and a team that follows another method models it as its own process.
