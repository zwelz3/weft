# 0017. A local MCP service gives agents Weft's capture and serve tools

- Status: proposed (for [zwelz3/weft#42](https://github.com/zwelz3/weft/issues/42), step 1 of [docs/plans/mcp-service.md](../plans/mcp-service.md)); the numbered choices under Decisions for the maintainer await confirmation
- Date: 2026-12-08
- Implements: the contract of R9.1 to R9.4 of [docs/SPEC.md](../SPEC.md); [zwelz3/weft#42](https://github.com/zwelz3/weft/issues/42), [zwelz3/weft#90](https://github.com/zwelz3/weft/issues/90), and [zwelz3/weft#43](https://github.com/zwelz3/weft/issues/43) build the tools

## Context

[docs/plans/mcp-service.md](../plans/mcp-service.md) states an MCP service with nine tools in two directions. Capture tools let an agent edit SysML v2 text in a checkout until sysml-toolkit's checks and the project's policy shapes pass. Serve tools run an intent on a recorded ref (decision [0010](0010-model-holon.md)). R9.1 to R9.4 of [docs/SPEC.md](../SPEC.md) state the requirements, and the brief asks for a record that fixes the tool contract, the transport, the write scope, the packaging, and how `apply_transformation` reaches the toolkit. The brief left open whether the toolkit's Python bindings expose the transformation API at the commit decision [0002](0002-sysml-toolkit-for-parsing-and-checking.md) pins.

The facts below were established on 2026-12-08 against sysml-toolkit `c8d256b` with the patch series of `toolkit/patches/` (patches `0001` to `0004`), the standard library at `de1070a`, holonic `4bb7e46`, and `models/fprime-comccsds/` at `e326850` with the packaged profile (`weft.profile.source()`).

### The toolkit's Python bindings

The bindings (`crates/sysmlv2-py/src/lib.rs`) export the classes `Session`, `EditBatch`, `CommitReport`, `Element`, `Reference`, `Finding`, `SatisfactionClaim`, and `LspServer`, and the function `check`. The table gives each tool of R9.1 against them.

| Tool | Binding at the pin | Result on `models/fprime-comccsds/` | Source positions |
|---|---|---|---|
| `check` | `sysmlv2.check(sources, lib=None) -> list[Finding]`, over `(unit name, text)` pairs | No finding with the standard library, in 0.5 s. With `subject queue : NoSuchType;` written into `comqueue-requirements.sysml`, one referential warning, `unresolved reference`, at line 13, column 19. The binding takes no strict flag, so `--strict` is the caller's reading of warnings as failures. | `Finding` carries the start (`line`, `col`) and no end. The Rust `CheckFinding` it is built from carries the byte span (`span`), and the binding drops it. |
| `lint` | None. The lint crate (`sysmlv2-lint`) reaches the bindings only through `LspServer`, whose push mode publishes parse and context diagnostics and no lint diagnostic. A `didOpen` of a unit with an import that declares no visibility, and a definition named `spare_wheel`, published one diagnostic from source `sysmlv2` and none from source `sysmlv2 lint`. | Not reachable from Python; through the CLI, 13 `info` findings (next paragraph) | The CLI's `lint --format json` gives byte offsets and start and end lines and columns (`CLI.md`, section 2a). |
| `describe_element` | Composed from `Session.resolve`, `metaclass`, `name`, `qualified_name`, `owner`, `features`, `typings`, `members`, `references`, `derived(element, "shortName")`, and `tree_json(root=..., ids=True)` | `ComQueueRequirements::queueIncomingBuffers` is a `RequirementUsage` with short name `SVC-COMQUEUE-001`, one feature `queue` (`ReferenceUsage`), and one reference to it, from its `satisfy`. `resolve` takes a qualified name whose segments may be short names (`ComQueueRequirements::'SVC-COMQUEUE-001'`) and returns `None` for a bare short name. | `Reference.span` is a byte span. `tree_json` gives each element's `site` (file, line, column of its name), a position without an end. |
| `list_members` | `Session.members(element)` | `ComQueueRequirements` has 26 members: 13 requirement usages, each followed by an unnamed `SatisfyRequirementUsage`. | As for `describe_element` |
| `apply_transformation` | `Session.edit() -> EditBatch` with `rename(element, new_name)`, `insert_member(owner, text)`, `remove(element)`, and `extract_definition(usage, name=None)`, applied by `Session.commit(batch) -> CommitReport`, which raises `RefusedError` and leaves the session unchanged. `EditBatch` also has `set_feature_value`, `insert_top_level`, `retarget`, and `inline_definition`. | `rename` of `queueIncomingBuffers` changed two lines of one unit, the declaration and the `satisfy` that references it, and moved two element identifiers. `insert_member` and `remove` committed. `extract_definition` was refused on 104 usages without an inline body, 20 requirement usages, and 51 metadata usages, and committed on `ComCcsds::comCcsdsConfig` once a definition name was given; without one, the name clashed. | Not applicable; `Session.units()` and `Session.source(unit)` give each unit's text after a commit. |
| `render_view` | `Session.to_plantuml(element=None, view="tree", ...)`, with the views `tree`, `interconnection`, `state`, `action`, `sequence`, `case`, and `mixed` | `ComCcsds` rendered as 5,754 characters of PlantUML in the tree view and 2,762 in the interconnection view | Not applicable |

The transformation API is therefore exposed at the pin, and `apply_transformation` reaches it in process. `lint` has no binding, and `check` findings have no end position.

No `sysmlv2` executable is built for Weft. `scripts/build_toolkit.py` builds the bindings wheel with maturin, CI caches only that wheel, and no `sysmlv2` executable is on the path or in the toolkit's build tree. A release build of `sysmlv2-cli` from the pinned source without the patch series, into a separate target directory, took 3 minutes 14 seconds. That executable's `check --strict --lib` exits 0 on the F Prime model and its profile. Its `lint --format json --lib` reports 13 findings, all `naming-convention` at `info` (enumeration literals such as `on_change` that F Prime names in snake case), each with byte offsets and start and end positions.

### The MCP Python SDK

The PyPI package `mcp` is at 2.3.0, its latest release, under the MIT license, and requires Python 3.10 or later. Version 2 renamed `FastMCP` to `mcp.server.mcpserver.MCPServer` and changed other interfaces, so code written for 1.x (latest 1.30.0) does not run on it. On Linux, its dependency closure is the same 28 distributions on Python 3.11, 3.12, and 3.13, each with the license its metadata declares.

| License | Distributions |
|---|---|
| MIT | `mcp` 2.3.0, `mcp-types` 2.3.0, `annotated-types` 0.8.0, `anyio` 4.16.0, `attrs` 26.1.0, `h11` 0.16.0, `jsonschema` 4.26.0, `jsonschema-specifications` 2025.9.1, `pydantic` 2.14.4, `pydantic_core` 2.50.5, `PyJWT` 2.15.1, `referencing` 0.37.0, `rpds-py` 2026.9.1, `truststore` 0.10.5, `typing-inspection` 0.4.5 |
| MIT-0 | `cffi` 2.1.1 |
| BSD-3-Clause | `click` 8.5.1, `httpcore2` 2.18.1, `httpx2` 2.18.1, `idna` 3.21, `pycparser` 3.12, `sse-starlette` 3.7.1, `starlette` 1.10.0, `uvicorn` 0.56.0 |
| Apache-2.0 | `opentelemetry-api` 1.46.1, `python-multipart` 0.0.34 |
| Apache-2.0 OR BSD-3-Clause | `cryptography` 51.0.1 |
| PSF-2.0 | `typing_extensions` 4.16.0 |

Each of these is compatible with Apache-2.0 (AGENTS.md rule 13). On Windows the closure adds `pywin32` (312), whose metadata declares the PSF license and whose wheel also carries `adodbapi` under LGPL-2.1, Scintilla under a permissive notice, and a Microsoft stub library under MIT. Weft would declare `pywin32` through `mcp` and not ship it, so the LGPL-2.1 component is installed beside Weft and not redistributed with it. It is recorded here because Weft's CI runs on Windows. `weft[mcp]`, with `pyshacl`, `rdflib`, and holonic at `4bb7e46`, resolves on Python 3.11 and 3.13 with `uv pip compile`.

A throwaway server built with `MCPServer` and one tool with a structured output answered `list_tools` and `call_tool` from the SDK's `Client` in the same process (`Client(server)`), and over standard input and output from a subprocess (`Client(StdioServerParameters(...))`), on Python 3.11.18, 3.12.3, and 3.13.18, each run in a network namespace without interfaces and with the proxy variables unset. The tool's input and output schemas were generated from its signature. On Python 3.11, pydantic refuses `typing.TypedDict` in an output type and requires `typing_extensions.TypedDict`.

### Where the toolkit writes

`Session.commit` changes the text of the units the session holds and writes no file. `insert_top_level` names an existing unit: a commit naming `../../outside.sysml` was refused with `no unit named`. The toolkit refuses an edit to a library element (`library elements are read-only: ScalarValues::Real`). The only file the bindings write is the prepared standard library cache (`crates/sysmlv2-model/src/libcache.rs`, the write and rename at lines 128 to 130), in `$SYSMLV2_CACHE_DIR`, else `$XDG_CACHE_HOME/sysmlv2`, else `$HOME/.cache/sysmlv2`; `SYSMLV2_LIB_CACHE=off` turns it off. On the F Prime model, turning the cache off raised `check` from 0.5 s to 2.1 s and a session with the library loaded from 0.02 s to 1.4 s. Writing an edited unit back to the checkout is therefore Weft's code, and confining writes to the checkout is Weft's responsibility.

### holonic and `validate`

[zwelz3/weft#90](https://github.com/zwelz3/weft/issues/90) recorded that holonic's `run_shacl` called pyshacl without `advanced=True`, so no shape with an `sh:SPARQLTarget` applied. At `4bb7e46`, the commit decision [0003](0003-holonic-for-graph-organization.md) pins, `src/holonic/_membrane.py` line 105 calls `pyshacl.validate(..., allow_infos=True, advanced=True, inplace=True)`. `HolonicDataset.validate_membrane` returns a `MembraneResult` whose `focus_node_counts` maps each boundary node shape that has a target, by IRI, to the number of focus nodes its targets select, `0` included, and gives no entry to a property shape, a blank-node shape, or a shape with `sh:deactivated true`. It raises `holonic.ShapeTargetError` when a shape's targets cannot be evaluated. `src/weft/test/test_holons.py` asserts those counts for `ComponentBearerShape` and `StereotypedElementShortNameShape` on the F Prime model's version holon. These are the counts R9.2 asks for.

## Decision

Weft offers the tools of R9.1 to R9.3 as an MCP server that runs as a local process over standard input and output. The service is a tier 0 feature (decision [0001](0001-git-is-the-record.md)).

### Process and project

The service is started on one project, with the options `weft report` takes: `--root` (the project's root directory, in a git working tree; `.` by default), `--configuration` (the project's `weft.toml`), `--sources` (repeatable patterns that select the model's sources), `--profile` (add the profile the Weft package ships to the sources), and `--library` (the standard library directory; `$WEFT_SYSML_LIBRARY` by default). The checkout is the git working tree that holds `--root`, at its top level. Options are fixed for the life of the process; the service does not read MCP roots from the client.

Every tool call reads what it needs from disk when it runs and keeps no model state between calls, so an edit the agent makes with its own tools is visible to the next call (choice 5). The capture tools read the project's sources as `weft.versions.working_tree_files` selects them: files the index tracks, matched by the source patterns, that are regular files and not symbolic links in the working tree (choice 6). They pass the toolkit each source under its path relative to `--root`, as the derivation does ([docs/graph-contract.md](../graph-contract.md), IRI minting), and add the packaged profile under `--profile`.

Toolkit calls run in a worker thread, and one call runs at a time.

### The tool contract

The tool names, their input schemas, and their output schemas below are Weft's first public interface and fall under the API contract, which breaks cheaply before 1.0. An IRI in an output falls under the graph contract (AGENTS.md rule 3). Each input and output is a JSON object, and the service publishes its JSON Schema through the MCP `tools/list` result. A field marked optional may be omitted; an output field documented as nullable is present with `null`.

Three types recur.

- A position is `{"path": string, "line": integer, "column": integer}`. `path` is relative to the checkout's top level with `/` separators, or, for a source the Weft package ships, its fixed name (such as `weft/library/WeftProfile.sysml`) with `packaged: true` beside it. `line` and `column` are 1-based, and `column` counts Unicode code points (choice 9).
- A span is `{"path": string, "start": {"line", "column"}, "end": {"line", "column"}}`, with `end` exclusive and `path` as in a position.
- An element summary is `{"qualified_name": string | null, "name": string | null, "short_name": string | null, "metaclass": string, "site": position | null}`. `site` is the position of the element's name, or `null` for an element with none.

An element is named in an input by its qualified name (`ComQueueRequirements::queueIncomingBuffers`, whose segments may be short names) or by its declared short name alone (`SVC-COMQUEUE-001`). A bare short name is looked up among the project's elements; a name that matches none or more than one is refused, and the refusal lists the matches.

A tool that cannot do what it is asked returns an MCP tool error (`isError: true`) whose text states why: an element that does not resolve, a refused transformation, a write outside the scope below, a source that does not parse when the tool needs a model, or an unreadable configuration. A finding about the model is not an error; it is data in the output.

#### `check`

Runs sysml-toolkit's check over the project's sources with the standard library, as `sysmlv2 check --strict --lib` does.

- Input: `{"paths"?: [string]}`. The check always resolves every project source; `paths`, relative to the checkout's top level, limits the findings reported to those sources.
- Output: `{"passed": boolean, "findings": [finding]}`, where a finding is `{"severity": "error" | "warning", "stage": "parse" | "context" | "referential" | "semantic", "rule": string | null, "message": string, "span": span}`. `passed` is true when the project has no finding at all, because `--strict` fails on warnings.

#### `lint`

Runs sysml-toolkit's lint over the project's sources with the standard library, under the project's `sysmlint.json` beside `weft.toml` when there is one and the toolkit's default rules otherwise.

- Input: `{"paths"?: [string]}`, as for `check`.
- Output: `{"passed": boolean, "findings": [finding]}`, where a finding is `{"severity": "error" | "warn" | "info" | "hint", "rule": string, "message": string, "element": string | null, "span": span | null}`. `passed` is true when no finding is at `warn` or `error` (choice 12). `element` is the toolkit's spelling of the element the finding is about. A `lint-config` finding has no span. The service applies no lint fix.

#### `describe_element`

- Input: `{"element": string}`.
- Output: the element summary of the element, and `{"iri": string | null, "owner": element summary | null, "features": [element summary], "typed_by": [element summary], "specializes": [element summary], "referenced_from": [span], "trace_links": [{"property": string, "target": string}]}`. `iri` is the IRI the derivation mints for the element (decisions [0009](0009-iri-bases.md) and [0014](0014-library-package-element-bases.md)), and `null` for an element the derivation mints none for. `trace_links` gives each trace link the normative graph derived from the working tree emits for the element, as property IRI and target IRI ([docs/graph-contract.md](../graph-contract.md), Trace links).

#### `list_members`

- Input: `{"element": string}`, a package or a definition.
- Output: `{"element": element summary, "members": [element summary]}`, the element's owned members in source order, unnamed members included.

#### `apply_transformation`

Applies one transformation through the toolkit's transformation API and writes the changed sources.

- Input: `{"operation": "rename" | "insert_member" | "remove" | "extract_definition", "element": string, "new_name"?: string, "text"?: string, "definition_name"?: string}`. `rename` requires `new_name`; `insert_member` requires `text`, the textual notation of the member to insert into `element`; `extract_definition` takes `definition_name` optionally.
- Output: `{"changed": [{"path": string, "diff": string}], "notes": [string]}`. `diff` is a unified diff of the file. `notes` are the toolkit's non-fatal observations about the commit. Every byte of a file outside the toolkit's edit is unchanged, and a file the edit does not touch is not written.

One call applies one operation (choice 10). A refused transformation writes no file.

#### `render_view`

- Input: `{"view": "tree" | "interconnection" | "state" | "action" | "sequence" | "case" | "mixed", "element"?: string, "horizontal"?: boolean, "show_values"?: boolean, "show_notes"?: boolean, "show_metadata"?: boolean, "show_inherited"?: boolean}`. Without `element` the view covers the whole project.
- Output: `{"plantuml": string}`. The service does not run PlantUML.

#### `validate`

Runs the project's policy shapes over a version holon, as R9.2 states.

- Input: `{"ref"?: string}`, a recorded ref by its name or full name. Without `ref`, the version holon is derived from the working tree.
- Output: `{"holon": string, "commit": string | null, "configured_at": string | null, "conforms": boolean, "results": [{"severity": "Violation" | "Warning" | "Info", "shape": string | null, "focus_node": string | null, "path": string | null, "value": string | null, "message": string}], "focus_node_counts": {shape IRI: integer}, "untargeted": integer}`. `commit` is the commit the ref resolved to, `null` for the working tree. `configured_at` is the commit whose `weft.toml` the derivation used, `null` when it used the working tree's (decision 0010, as amended for W3). `focus_node_counts` has an entry for each policy node shape that has a target, `0` included, and none for a property shape or an `sh:or` member. `untargeted` is the number of typed interior nodes no shape targets; the nodes themselves are not listed.

A recorded ref is derived with `weft.versions.derive_version` and its holon IRI is its version holon's (decision 0010). The working tree is derived from the sources the capture tools read, with the working tree's configuration and policy shapes, into a holon at `{project base}holon/working-tree` that exists for the one call in the service's in-memory dataset and is outside the graph contract, as decision 0010 keeps working holons (choice 8).

#### `list_intents` and `run_intent`

The names are fixed here. `list_intents` takes no input. `run_intent` takes `{"intent": string, "ref": string, "focus"?: string}` and reads recorded refs only (R9.3). Their outputs depend on the intent definitions of [zwelz3/weft#40](https://github.com/zwelz3/weft/issues/40) and OQ17, and the revision of this record that [zwelz3/weft#43](https://github.com/zwelz3/weft/issues/43) makes fixes them (choice 11). The agent the provenance names is read from the `clientInfo` the MCP client sends when it connects.

#### Tool annotations

Every tool except `apply_transformation` is declared `readOnlyHint: true`. `apply_transformation` is declared `readOnlyHint: false`, `destructiveHint: true`, and `idempotentHint: false`, because `remove` deletes text.

### Write scope

Only `apply_transformation` writes, and it writes only sources the capture tools read. Before it writes, Weft checks that each changed source is still, after resolving symbolic links, a regular file under the checkout's top level, that it is not a source the Weft package ships, and that its bytes on disk equal the bytes the call read. A source that fails a check refuses the whole call. The changed files are written each to a temporary file in its own directory and renamed over the original, and a failure before the last rename restores the files already renamed, so a call writes all its files or none. R9.4's acceptance criterion is tested with a source pattern that selects a tracked file beside a symbolic link to a file outside the checkout.

The toolkit's library cache is the one file the toolkit writes. The service turns it off (`SYSMLV2_LIB_CACHE=off`) unless the person who starts the service sets `SYSMLV2_CACHE_DIR`, so by default no tool writes outside the checkout (choice 7).

The service does not commit, stage, push, or open a pull request. The agent's harness or the person does.

### How the capture tools reach the toolkit

`check`, `describe_element`, `list_members`, `apply_transformation`, and `render_view` call the bindings in process, as the table under Context gives them. `describe_element` reads the IRI and the trace links from Weft's derivation of the working tree (`weft.toolkit.export` and `weft.normative.derive`), which took 2.6 s on the F Prime model, and every other field from a `Session`.

`check` and `lint` reach the toolkit through two patches to the bindings, each a feature patch with its own test in the bindings' smoke test (decision [0011](0011-toolkit-patches.md)): one adds `span` (byte offsets) and the end line and column to `Finding`, and one adds `sysmlv2.lint(sources, lib=None, config=None)`, which returns the CLI's lint findings with their spans (choice 4). Until they land, `check` returns a span whose `end` equals its `start`, and `lint` is not offered.

### How `validate` reaches holonic

`validate` builds the version holon with `weft.holons.build_holons` on holonic's in-memory backend and calls `HolonicDataset.validate_membrane` on it. The result fields map to the output as named. A `ShapeTargetError` is a tool error that names the shape. `validate` relies on holonic `4bb7e46` for SPARQL-based targets and per-shape counts, and needs no holonic change.

### Packaging

The service is the module `weft.service` in the `weft` package, behind the optional extra `weft[mcp]`, which requires `mcp>=2.3,<3` (choices 1 and 3). It starts with `weft mcp`, a subcommand of the existing `weft` console script, which imports `mcp` only when that subcommand runs and states the extra to install when it is missing (choice 2). The tools are functions in `weft.service` that take and return the schemas above, so the command surface of R10.1 can call them without MCP.

The pull request that adds the extra adds `mcp` to `pyproject.toml` and `pixi.toml` and a row to [docs/VERSIONS.md](../VERSIONS.md) with the version reviewed here.

### What the service does not do

The service makes no network request (AGENTS.md rule 9): it offers no HTTP or SSE transport, and it starts none of the SDK's HTTP components. It does not commit, stage, push, or open pull requests. It offers no open query endpoint: no tool takes SPARQL or a toolkit query expression (`Session.query`), and the serve direction reaches the model only through the intents the model holon offers. It offers MCP tools only, and no resources or prompts. It does not record the arguments of a call or the prompt that led to it (AGENTS.md rule 2), and writes diagnostics only to standard error.

## Decisions for the maintainer

Each choice below states the default this record takes and its alternative. The defaults are agent defaults until the maintainer confirms them.

1. **Packaging.** Default: the optional extra `weft[mcp]` in the `weft` package. Alternative: a separate package in its own repository, as decision [0015](0015-flexo-mirror-extension.md) places the Flexo mirror, which keeps `mcp` and its 27 dependencies out of `weft`'s extras entirely.
2. **Entry point.** Default: the subcommand `weft mcp` of the existing `weft` console script. Alternative: a second console script, `weft-mcp`, so that an agent harness's configuration names one executable with no subcommand.
3. **SDK major version.** Default: `mcp>=2.3,<3`. Alternative: `mcp<2`, the 1.x line (1.30.0) with `FastMCP`, which a later move to 2.x would rewrite.
4. **How `check` and `lint` reach the toolkit.** Default: two feature patches to the bindings, end positions for `check` findings and a `lint` function, in `toolkit/patches/` (decision 0011). Alternative A: run the toolkit's CLI as a subprocess with `--format json`, which gives both now but requires CI to build and every installation to provide a `sysmlv2` executable at the pinned commit with the patch series. Alternative B: ship `check` with start positions only and defer `lint` until the toolkit releases a binding for it.
5. **State between calls.** Default: each call reads the sources from disk and keeps no session. Alternative: one session for the life of the process, updated by `apply_transformation`, which is faster and does not see an edit the agent makes with its own tools until a reload.
6. **Which files are sources.** Default: tracked files only, as `weft.versions.working_tree_files` selects them, so a new file is checked once the agent or the person adds it to the index. Alternative: also untracked files that git does not ignore, which sees a new file at once and adds a second selection rule beside the one recorded refs use.
7. **The toolkit's library cache.** Default: turned off unless `SYSMLV2_CACHE_DIR` is set, so the service writes nothing outside the checkout without being told to, at about 1.5 s per call on the F Prime model. Alternative: the toolkit's default location (`$XDG_CACHE_HOME/sysmlv2` or `$HOME/.cache/sysmlv2`), with R9.4 read as covering the model files only.
8. **The working tree's holon in `validate`.** Default: a holon at `{project base}holon/working-tree` that exists for one call and is outside the graph contract. Alternative: no IRI for the working tree in the output, with `holon` set to `null`, so that no unrecorded IRI reaches a consumer.
9. **Column unit in positions.** Default: Unicode code points. Alternative: UTF-8 bytes, as the toolkit counts them, which is exact for byte-oriented tools and off by one or more on any line with a non-ASCII character before the position.
10. **Operations per `apply_transformation` call.** Default: one. Alternative: a list applied as one toolkit batch, atomic across operations, in which every element is named as it is before the batch.
11. **Serve tool outputs.** Default: names and inputs fixed here, outputs fixed when #43 revises this record after #40. Alternative: fix the outputs now from decision 0010's description of a run, and change them in #43 if #40 requires.
12. **`lint` on the stand-in model.** The brief's acceptance criterion 2 expects no `lint` finding on the stand-in model, and the F Prime model has 13 `info` findings from `naming-convention`. Default: the criterion counts findings at `warn` and `error` only, and `info` and `hint` findings are reported and do not fail. Alternative: `models/fprime-comccsds/` gains a `sysmlint.json` that turns `naming-convention` off for enumeration literals, so the model reports none.

## Consequences

The tool names and schemas are an API contract that the service's tests assert against the `tools/list` result, so a change to them is visible in a pull request.

The bindings gain two patches before `lint` is offered. Each changes no JSON the toolkit emits and is not a graph-contract change.

`describe_element` and `validate` derive the working tree on every call, which took 2.6 s for the derivation on the F Prime model and more with the library cache off.

An agent's working loop is: edit text with its own tools or `apply_transformation`, `check` and `lint` until they pass, `validate` until the policy shapes conform, and hand the change to a person or harness, which commits it and opens the pull request (decision 0001). Nothing the service does reaches the record without that commit.

`weft[mcp]` brings 28 distributions on Linux, and `pywin32` besides on Windows. The structured-output types the tools use come from `typing_extensions`, because pydantic refuses `typing.TypedDict` on Python 3.11.

This record settles no open question in [docs/OPEN-QUESTIONS.md](../OPEN-QUESTIONS.md). OQ17's question of how a consumer without an intent discovers what to collect stays open; `list_intents` lists offered intents and does not answer it.

## Follow-up work

- A toolkit patch that adds the byte span and the end line and column to the bindings' `Finding` (choice 4).
- A toolkit patch that adds `sysmlv2.lint` to the bindings (choice 4).
- [zwelz3/weft#42](https://github.com/zwelz3/weft/issues/42): `weft.service`, the capture tools other than `validate`, the extra, the subcommand, and their tests through the SDK's in-process client.
- [zwelz3/weft#90](https://github.com/zwelz3/weft/issues/90): `validate`.
- [zwelz3/weft#43](https://github.com/zwelz3/weft/issues/43): `list_intents` and `run_intent`, with the revision of this record that fixes their outputs.

## Alternatives considered

- A networked transport (streamable HTTP or SSE). It needs a listening socket and authentication, and is a tier 1 addition if a shared deployment asks for it (decision 0001).
- Exposing the toolkit's `LspServer` to agents instead of tools. An agent's harness speaks MCP, not LSP, and the push server does not publish lint findings.
- A tool that runs a SPARQL query or a toolkit query expression over the model. It is an open query endpoint, which the serve direction rules out in favor of intents (decision 0010).
- Writing through `Session.from_files`, so that the toolkit names units by their paths on disk. Unit names are part of element identity (OQ2), and the derivation names each source relative to the project root, so the service passes texts under those names and writes the files itself.
