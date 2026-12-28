# Changelog

Entries are written at release time, from what shipped (AGENTS.md rule 10).

## [Unreleased]

## [0.0.6] - 2026-12-28

0.0.6 is a pre-alpha release. The model of Weft in `models/weft/` states which requirements it implements, and `docs/SPEC.md` (status `draft`, deprecated) repeats them. The graph contract in `docs/graph-contract.md` is at version 0.20.0, where 0.0.5 shipped 0.15.4, and is a draft. Five of the eight increments between them are minor increments, and none of the five is additive. Every IRI under `https://example.org/weft/`, the namespace of Weft's vocabularies, shapes, and shipped intent, is a draft until [zwelz3/weft#15](https://github.com/zwelz3/weft/issues/15) chooses the domain.

### Upgrading from 0.0.5

A project that defines no intent of its own, reads or keeps no provenance record of a run, queries no graph Weft derives, and calls no Python function of Weft's installs Weft's wheel and changes nothing else. The other steps are in the order in which a project takes them.

1. Install Weft's wheel. The bindings are unchanged, so an installation that holds `sysmlv2` `0.13.0+weft.8` needs no other file (Bindings below).
2. Steps 3 to 5 state everything that the "Changes from" entries of [the graph contract](https://github.com/zwelz3/weft/blob/v0.0.6/docs/graph-contract.md#versioning-of-the-contract), from "Changes from 0.15.4" to "Changes from 0.19.0", require of a project on 0.0.5. The entries give the detail. Where an entry names a version earlier than 0.20.0 for the `contract` key, such as `0.17.0`, state `0.20.0`, the only version this release accepts.
3. Review each query of a project's intent, and each query or shape a project applies to the report graph itself (the entry "Changes from 0.15.4"). The report graph now names every element that declares a short name. It also names each metadata definition that is the kind of a trace dependency, `WeftProfile::Trace` among them, with or without a short name. A query that selects by a name alone, such as `?element proj:shortName ?name`, returns the newly named elements as well. A query for the elements without a name, such as `?element oslc_rm:trackedBy ?issue FILTER NOT EXISTS { ?element proj:shortName ?name }`, no longer returns them. A query that selects elements by a class or a link needs no change.
4. Restate the `contract` key of each project intent's `intent.toml` as `contract = "0.20.0"`. Weft 0.0.6 refuses an intent that states any other version, and a run of it exits with 1 and writes this line on standard error:

   ```
   weft: the project's intent 'NAME': PATH/intent.toml: contract states version 0.15.4 of the graph contract, and the installed version is 0.20.0, which reads intents of its own minor version up to its patch version
   ```

   The refusal stops the runs of that intent and `list_intents`. It does not stop `weft check`, `weft validate`, `weft report`, or a run of another intent. An intent that states `0.20.0` is refused by Weft 0.0.5, so every installation that runs the intent moves to 0.0.6 with it.
5. Change each reader of a run's provenance record, and convert the records that 0.0.5 wrote, where a project stores them. A program that reads the `provenance` of a run's output uses the queries the contract gives for a record of 0.17.0 and of 0.20.0, whether or not it stores records. The 0.0.5 query for a commit returns no row on a record of 0.0.6 and reports no error. Two conversions apply to stored records, and the contract's migration notes give the queries before and after and the SPARQL update of each:
   - The entry "Changes from 0.16.3" (contract 0.17.0) moves `mdl:definitionHeadNamesCommit`, `mdl:definitionHead`, and `mdl:definitionDiffersFromHead` from the intent's shape graph to the run's working holon. It applies to the record of a run of a project's intent.
   - The entry "Changes from 0.19.0" (contract 0.20.0) replaces `mdl:commit` on the version holon and `mdl:sourceCommit` on a source holon by `mdl:usedCommit` on the traversal that read the holon. It applies to the record of every run.

   Each update converts the record of one run. The first is applied to a graph that holds that record alone, and the second to a graph that holds that record alone or with records 0.0.6 wrote. A store that holds each record in a named graph of its own applies them to one graph at a time. Do not apply the first update to a store that merged the records of several runs into one graph, nor the second where a holon has two commits in it. Each then reports no error and writes facts that no run recorded. Leave the earlier records of such a store as they are. A record that 0.0.5 wrote keeps its triples, so a reader of a store that holds both kinds runs both queries. The fields `ref` and `commit` of a run's output do not change.
6. Add the line `# synchronized-scope:` to an issue snapshot, and close the content projection in `weft.toml`, only when every Weft that reads the file is 0.0.6 or later. Weft 0.0.5 refuses a snapshot with the line. It refuses a `weft.toml` that holds `closed = [{ projection = "content" }]` in every command that takes its settings from the file, with `intent."NAME".closed must be a list of source holon names`.

A query written for the content graph, which is new in this release, reads a quantity in two forms (Element content for intents below).

### Changes a script or a program can notice

- The `provenance` of the output of `weft intent run` and of the MCP tool `run_intent` states the commits and the definition of a project's intent on other nodes (step 5 above, and Graph contract below).
- `weft intent run` takes `--working-tree` in place of the ref. A command line with neither or with both exits with 2, as a command line without a ref did in 0.0.5. The output of a run on the working tree holds the field `working_tree` and null `ref` and `commit`. The output of a run on a recorded ref has the fields it had.
- The `denial` of a run's output gains the field `projection` when the closed input is the content projection, and only then.
- The report graph names more elements and gains `proj:traceKind` and `proj:definition` (Trace kinds and element names below). `weft report`, `weft report --compare`, and `weft docs` write for the F Prime model of this repository what 0.0.5 wrote, byte for byte.
- `weft report` changes for an issue snapshot that has a `status` column or a scope line, and for no other (Issue status and snapshot scope below). In the JSON, an issue gains `status`, `state` can hold `outside the snapshot's scope`, and the gap kind `out-of-scope-issue` is listed for a ref paired with a snapshot that states a scope.
- A heading line of an issue snapshot that Weft does not read is refused with a message that quotes it: `FILE:3 is '# LINE', a heading line this version of Weft does not read; the lines before the table are '# synchronized-at:', '# synchronized-from:', and an optional '# synchronized-scope:', in that order`. 0.0.5 wrote that the header has no column `key, state, ...`.
- A `weft.toml` that is not valid UTF-8 is reported as `weft: FILE: not valid UTF-8`, followed by `; it begins with a UTF-16 byte order mark, so save it as UTF-8` when it does. 0.0.5 wrote the decoder's message without the file's name. The exit statuses do not change: `weft check` and `weft validate` exit with 2, and `weft report` with 1. The change closes [zwelz3/weft#231](https://github.com/zwelz3/weft/issues/231) and is an outside contribution ([zwelz3/weft#260](https://github.com/zwelz3/weft/pull/260)).
- A `weft.toml` that begins with a UTF-8 byte order mark is read. 0.0.5 refused it with `Invalid statement (at line 1, column 1)`.
- The `weft` script calls `weft.cli.entry_point`, which ends the process without a last garbage collection. Standard output, standard error, and the exit status do not change. A finalizer of an object that only a collection would free does not run at exit. A caller in Python still calls `weft.cli.main`.
- In Python, the dataset `weft.holons.build_holons` returns holds the interior of each version holon by reference, and a write to it raises `weft.referenced_graphs.ReadOnlyGraphError`. `weft.runner.IntentRun` gains the last field `working_tree` and allows `None` in `ref` and `commit`. `weft.runner.definition_state` takes the working holon's IRI as its first argument. `weft.holons.version_context` takes a third argument. `weft.report.issue_states` returns the state, the reason, and the status of each issue, where it returned a pair. `weft.report.Link` gains the last field `status`. `weft.adapters.issue_columns` replaces `issue_key_column`. `weft.toolkit.Export` and `weft.versions.WorkingTreeDerivation` gain a required last field, `library_names` and `exported`, so code that unpacks or constructs either changes. Other named tuples gain fields with defaults, so code that unpacks one changes. The "Changes from" entries of the graph contract list the additions that came with a change of the contract.

### Runs on the working tree

- `weft intent run INTENT --working-tree --focus FOCUS` runs a shipped intent or one of the project's on the working tree (decision 0010, Runs on the working tree; R7.12). It reads the files git tracks, with the contents the working tree holds, as `weft validate` does without a ref. It reads no file git does not track, and it refuses an untracked `weft.toml`.
- The run derives no recorded ref and needs no commit that holds the model. It therefore runs on a branch that `weft.toml` does not record, and a recorded ref that does not derive does not stop it.
- The output names no commit as the model's version. Its field `working_tree` holds the commit `HEAD` names (`head`), whether a file the run read differs from that commit (`differs_from_head`), those files (`changed`), the files the source patterns match that git does not track (`untracked`), the source tables read (`sources`), the ref whose tables they are (`paired_ref`), the checked-out branch (`branch`), and the tables of that branch the run did not read (`left_out_sources`).
- The run reads the `[source.<name>]` tables that name the ref marked current and those that name no ref. A table that names a commit in `at` has its file read at that commit. The file of any other table is read from the working tree, and the run stops when git does not track it.
- A completed run writes on standard error which files and source tables it read, and one line for each untracked file a source pattern matches. With `--json` it writes none of these lines.
- The provenance record states `mdl:workingTreeHead` and `mdl:filesDifferFromHead` on the run's working holon, a node no other run has.
- `weft.runner.run_in_working_tree` makes the same run from Python. The MCP tool `run_intent` reads recorded refs only.
- [The guide](https://github.com/zwelz3/weft/blob/v0.0.6/docs/guide/project-intents.md#running-the-intent-on-the-working-tree) runs an intent on the working tree step by step, with the files of its example in `docs/guide/example/6-intent/`.

### Element content for intents

A project's intent can read the content of the model's elements from the content graph, a third projection graph of the version holon (decision 0010, Element content; R7.14). 0.0.5 gave an intent the summary alone: the names, classes, and links of the elements, and the text of a requirement or a concern.

- The content graph states the text of an element's documentation (`proj:documentation`), each feature that has a value (`proj:valuedFeature`, `proj:featureName`, `proj:valueIsDefault`), and each annotation by a metadata definition of the project or of a library package other than the profile (`proj:metadata`, `proj:metadataDefinition`), with the values of the annotation's features at any depth (`proj:nestedFeature`).
- A value is one `proj:valueItem` for each item, in order (`proj:position`). An item is a text, an integer, a real, or a boolean (`proj:value`), or a reference to a feature (`proj:valueElement`), or a quantity.
- A quantity is a number and a reference to its unit, and the graph holds no text of the unit. `5 [kg]` is an item with `proj:numericValue` and `proj:measurementReference`, the element the model names in the brackets. The unit has `proj:qualifiedName` and, when it declares one, `proj:shortName`. A unit of the standard library has the same IRI in every project.
- A unit that is an expression is stated as factors. `5 [kg*m/s^2]` is an item with `proj:numericValue` and one `proj:unitFactor` for each reference, each with `proj:measurementReference` and an integer `proj:exponent`, which is negative in a divisor.
- An item has a `proj:measurementReference` or `proj:unitFactor` values and never both. A query for every quantity therefore reads both forms, joined by `UNION`. The contract gives that query under "Changes from 0.18.0", and `models/profile-corpus/intents/queries/element-content.rq` constructs both forms for an intent. A query that matches `proj:measurementReference` on the item alone misses each quantity whose unit is an expression and reports no finding for it.
- An item that is a quantity has no `proj:value`, so a query for `proj:value` returns no number without its unit.
- An intent declares that it reads the content with the table `[projections]` of its `intent.toml`, whose key `content` names a CONSTRUCT query. An intent without the table reads the summary alone, and its runs return what they returned.
- A project closes the content for one intent with `closed = [{ projection = "content" }]` in the intent's `[intent.<name>]` table. A run of that intent is then denied, exits with 1, and names the projection in `denial`. The summary cannot be closed, and the text of a requirement or a concern is in it.
- A version holon has a content graph, `{version holon IRI}/projection/content`, only when an intent the configuration offers reads it. No report, page, or validation reads the graph.
- A run on a recorded ref and a run on the working tree both read the content. The MCP tool `run_intent` reads it on a recorded ref.
- `models/profile-corpus/` defines the intent `maintenance`, which uses every term of the content graph. [The guide](https://github.com/zwelz3/weft/blob/v0.0.6/docs/guide/project-intents.md#reading-documentation-values-and-project-metadata) writes such an intent step by step, with its files in the same directory, and the section Content graph of the graph contract lists every term and every form of a value.

What the content graph does not read is under "What is not built or not read" below.

### Trace kinds and element names

- A project gives its trace dependencies kinds of their own with metadata definitions that specialize `WeftProfile::Trace`. The report graph states each kind of a trace dependency with `proj:traceKind`, in the prefix form (`#Kind dependency a to b;`) and the body form (`dependency a to b { @Kind; }`) alike. A plain `#trace` dependency has the kind `WeftProfile::Trace`. An intent can therefore select dependencies by kind (decision 0025, proposed).
- The report graph gives `proj:shortName`, `proj:qualifiedName`, and `proj:declaredName` to every element that declares a short name, whatever its kind and whether or not anything links to it. 0.0.5 named an element of another kind than a requirement, a concern, a verification case, or a part usage only when a link named it. A run of an intent on an element that nothing links to therefore holds the element's names.
- `proj:definition` links each element the report graph names to each definition the toolkit reports for it.
- `models/profile-corpus/` defines the intent `prerequisites`, which selects dependencies by kind.
- Reports do not use the added names. A report labels an element by its IRI when only the added names name it, as in 0.0.5 ([zwelz3/weft#268](https://github.com/zwelz3/weft/issues/268)).

### Issue status and snapshot scope

An issue snapshot that a project's own synchronization step writes can hold two parts that `weft sync issues` does not write (decision 0026, proposed; R5.4, R8.2).

- The optional column `status` holds the issue system's own status name. The matrix shows it after the state, as `ticket:PROJ-7 (trackedBy, open, In Review)`, and the JSON holds it under `status`. The adapter emits it as `iss:status`.
- The optional third heading line `# synchronized-scope:` holds the key prefixes the snapshot covers, separated by `;`. A key that a prefix covers and the snapshot does not hold is `not synchronized`, as in 0.0.5. A key of the same issue system that no prefix covers is `outside the snapshot's scope`, and the gap analysis lists it under "Issue keys outside the scope of the issue snapshot". The report's synchronization line states the prefixes. A row whose key starts with none of the prefixes stops the command.
- Without the line, every key the snapshot does not hold is `not synchronized`, as in 0.0.5.
- `weft report --compare` compares an issue's state and state reason, and not its status.
- Weft 0.0.5 ignores the column and refuses a snapshot with the scope line.

### Run cost

- A commit is derived once per call. Two recorded refs that name one commit shared no work in 0.0.5. `weft intent run` given a ref, `run_intent`, `weft report`, and `weft docs` derive the refs this way.
- `weft.runner.run_each_in_checkout` runs one intent on several focus elements of a recorded ref over one derivation, and returns a run or the error of each focus.
- The dataset of a run, a report, or the pages refers to each ref's normative graph in place and no longer copies it into the version holon. The code that does so is Provisional until holonic provides it ([zwelz3/weft#270](https://github.com/zwelz3/weft/issues/270)).
- The `weft` command ends without a last garbage collection.
- No derivation is kept between calls, and a run given a ref still derives every recorded ref ([zwelz3/weft#263](https://github.com/zwelz3/weft/issues/263)).

### The model of Weft

- `models/weft/` is a SysML v2 model of Weft that Weft reads. It is the record of Weft's requirements and architecture (decision 0023, proposed). It holds the 70 requirements with their acceptance criteria, implementation statuses, and tests, the components of `src/weft/`, the `satisfy` claims, and the verification cases. `weft check` reports no finding on it, and `weft validate` passes with 11 Warnings, one for each requirement that no verification case verifies.
- `docs/SPEC.md` is deprecated. A requirement is added or changed in the model, and tests keep the file in agreement with the model while the file remains.
- The model is in the repository and not in the wheel.
- The version is written in three places, which change together in a release commit: `__version__`, the `version` of the model's `SpecificationRecord` metadata, and the front matter of `docs/SPEC.md`.

### Commands

- `weft intent run`: `--working-tree`, the content projection, and the provenance record above.
- `weft report`: the status, the scope, and the new kind of gap above. Its output is otherwise unchanged.
- `weft mcp`: `run_intent` returns the changed provenance record and reads the content projection for an intent that names it. Its input does not change, and no tool is added.
- `weft docs`: the pages hold the report's matrix and gap analysis, which change as those of `weft report` do.
- `weft check`, `weft validate`, `weft init`, `weft library`, and `weft sync issues` take the options they took. Where one of them reads `weft.toml` or an issue snapshot, the changes above apply.

### Profile

The profile package and its shapes are unchanged from 0.0.5. `docs/profile.md` states how a project defines a trace kind.

### Bindings

- The bindings are unchanged from 0.0.4 and 0.0.5: sysml-toolkit 0.13.0 at commit `c8d256bdf6638d3f867e61850df332da43a0f9e9` with the eight patches of `toolkit/patches/`, under the version `0.13.0+weft.8`. An installation that holds that version upgrades with Weft's wheel alone.
- The three bindings wheels of this release are new builds of that source under the file names of the 0.0.4 and 0.0.5 assets, because a tag's run builds them without the cache. A mirror or a lock file that holds the bindings files of an earlier release keeps them and does not need the new ones ([zwelz3/weft#259](https://github.com/zwelz3/weft/issues/259)).
- Weft does not check the version of the installed bindings ([zwelz3/weft#236](https://github.com/zwelz3/weft/issues/236)).

### Graph contract

The contract is at version 0.20.0. It carries eight increments since 0.15.4, the version 0.0.5 implements. The five minor increments are not additive, and the three patch increments are additive. No release implements 0.16.0 to 0.19.0.

| Version | Kind | Change |
|---|---|---|
| 0.16.0 | Not additive | The report graph gains `proj:traceKind` and `proj:definition`, and names every element that declares a short name. Elements 0.15.4 emitted gain name triples |
| 0.16.1 | Additive | `iss:status` and `mdl:synchronizedScope`, for an issue snapshot's status column and scope line |
| 0.16.2 | Additive | The version holon `{project base}holon/working-tree` and the template of a run on the working tree, with `mdl:filesDifferFromHead` |
| 0.16.3 | Additive | The content graph and its terms, the template `…/projection/content`, `mdl:projectionUse`, the table `[projections]`, and the `closed` entry `{ projection = "content" }` |
| 0.17.0 | Not additive | The three definition terms of a run's record move from the intent's shape graph to the run's working holon ([zwelz3/weft#279](https://github.com/zwelz3/weft/issues/279)) |
| 0.18.0 | Not additive | A quantity with a named unit is read: `proj:numericValue` and `proj:measurementReference` |
| 0.19.0 | Not additive | A quantity whose unit is an expression is read: `proj:unitFactor` and `proj:exponent` |
| 0.20.0 | Not additive | A run's record states `mdl:usedCommit` on each traversal, and no longer `mdl:commit` or `mdl:sourceCommit` on the holon read ([zwelz3/weft#287](https://github.com/zwelz3/weft/issues/287)) |

0.18.0 and 0.19.0 change the content graph, which 0.0.5 did not derive: a value that 0.16.3 marked `proj:unreadValue` is read. The increments that change what a graph or a record of 0.0.5 holds are 0.16.0, which gives name triples to nodes 0.0.5 emitted, and 0.17.0 and 0.20.0, which move triples of a run's provenance record.

No IRI that 0.0.5 minted changes, and no existing term's range changes. The normative graph and the projection of a model are those of 0.0.5. Each version holon's context records `mdl:weftVersion` and `mdl:profileVersion` as `0.0.6`. `weft.vocabulary.CONTRACT_VERSION` holds the contract's version.

### Defects of 0.0.5 that are fixed

- The merged provenance records of two runs of a project's intent gave the intent's node two values of `mdl:definitionHead` when `HEAD` moved between the runs, and nothing stated which run applied which definition ([zwelz3/weft#279](https://github.com/zwelz3/weft/issues/279)). The record states the definition on the run's working holon (contract 0.17.0).
- The merged provenance records of two runs between which a ref moved gave the version holon two values of `mdl:commit`, and a source holon two values of `mdl:sourceCommit`, and nothing stated which run read which ([zwelz3/weft#287](https://github.com/zwelz3/weft/issues/287)). The record states each commit on the traversal that read the holon (contract 0.20.0). The defect covered the runs of a shipped intent and of a project's intent.
- A `weft.toml` that is not valid UTF-8 stopped a command with the decoder's message, which did not name the file ([zwelz3/weft#231](https://github.com/zwelz3/weft/issues/231), [zwelz3/weft#260](https://github.com/zwelz3/weft/pull/260)).
- A `weft.toml` with a UTF-8 byte order mark was refused.

### Specification and decisions

- R7.14, element content for an intent, is new and `verified`.
- R7.12 states the run on the working tree, and R7.1 and R7.6 refer to it. R3.1, R6.1, R7.6, R7.7, and R7.8 state the content graph and its template. R8.2 states the gap of a key outside a snapshot's scope. R7.1 and R7.9 each gain an acceptance criterion on the merged records of three runs.
- Decisions 0023 (the model of Weft is the record), 0025 (trace kinds and element names), and 0026 (issue status and scope) are new, each in state `proposed`.
- Decision 0010 is amended with the runs on the working tree, the element content, the definition facts and the commits of the holons read on nodes of the run, and the interior held by reference. Decision 0017 states that the IRI of the working tree's holon is in no output of the service, and decision 0024 states the order in which its pull request and the model of Weft merged.
- The designs of the run on the working tree, of the content projection, and of the `[projections]` and `closed` format are to be confirmed before 1.0 ([zwelz3/weft#269](https://github.com/zwelz3/weft/issues/269)).

### Documentation

- `docs/guide/reviewing-a-change.md` is new. It reviews a branch of a model with `weft check`, `weft validate`, `weft report --compare`, and `weft docs`.
- `docs/guide/project-intents.md` gains the run on the working tree, the reading of documentation, values, and project metadata, the value with a unit, and the closing of the content.
- `docs/guide/tests-and-issues.md` and `docs/guide/reporting.md` describe the status column and the scope line.
- `docs/holons-and-intents.md` shows a part of a content graph and a provenance record with `mdl:usedCommit`.
- `models/weft/README.md` describes the model of Weft and what its tests check.

### Development process

- `AGENTS.md` gains rule 24: a pull request that changes what `models/weft/` states changes the model with it. Rule 19 states that a macOS job no runner took does not hold a merge.
- CI's test jobs run the suite with four workers.

### Requirements this release does not implement

These requirements are `not-started`, as in 0.0.5:

- R1.5, a test that every run resolves shapes, vocabularies, and libraries with no network request. The commands make none except the two named under Installing, and no test asserts it for every run.
- R4.3, the alignment axioms in `ontology/weft-profile-alignment.ttl`.
- R7.2, the verification status intent.
- R8.3, the architecture maturity measures.
- R8.5, the comparison of architecture elements between two refs.
- R11.1 to R11.4, the toolkit identity patch series. The toolkit's identifier of an element therefore changes when the element or an element that owns it is renamed, and an IRI minted from the identifier changes with it. A requirement or concern with a declared short name is minted from that name.
- R12.1 and R12.2, the OWL export and the derived SHACL shapes for instance data.

These requirements are `in-progress`, as in 0.0.5:

- R2.5, the representation of ordered properties other than `ownedRelationship`.
- R3.2, one definition of the namespace of every vocabulary term.
- R9.1, the service's capture tools. `lint` is not offered ([zwelz3/weft#126](https://github.com/zwelz3/weft/issues/126)).
- R10.1, the command line's tool surface. `lint`, `describe_element`, `list_members`, `apply_transformation`, and `render_view` have no command. All but `lint` are reached through `weft mcp`.

R9.3, `list_intents` and `run_intent`, is `implemented` and not yet `verified`, as in 0.0.5.

### What is not built or not read

- The content graph marks a value it does not read with `proj:unreadValue` on the feature and states no item of it. A value is read as a whole or not at all, so a list with one unread item states no item. These values are unread:
  - A computed number, as in `1 + 2`, `f(1)`, and `(2 * 5) [kg]`.
  - Arithmetic on quantities, as in `2 [kg] + 300 [g]` and `2 * 5 [kg]`.
  - Several numbers with one reference, which SysML reads as a vector or a tensor, as in `(1, 2, 3) [kg]`.
  - A unit with an exponent that is no integer literal, as in `5 [m^0.5]`, and every other unit that is no product of integer powers of references, as in `5 [2*m]`.
  - A value written as a constructor, as in `new MassValue(5, kg)`.
  - A feature chain, as in `pump1.mass`, the name of an element that is no feature, and a real with more digits than an `xsd:double` holds.
- The content graph states no dimension, no conversion, and no zero shift, and Weft does not check that a unit fits the feature's type. `attribute mass : MassValue = 5 [m];` is emitted as written, as the number 5 with the unit `SI::metre`, and `weft check` reports nothing for it. Numbers of two quantities compare only when their units are the same: `5 [N]` and `5 [kg*m/s^2]` have different units in the graph.
- A usage has the values it states and not those its definition states. `proj:nestedFeature` is stated inside an annotation only, so no term links a part to a value nested in one of its attributes ([zwelz3/weft#284](https://github.com/zwelz3/weft/issues/284)).
- The content graph leaves out the annotations by the profile's and the standard library's metadata, and a comment that is not documentation.
- No triple of a version holon's template states which projection the template reads. Provisional ([zwelz3/weft#280](https://github.com/zwelz3/weft/issues/280)): Weft's runner makes the choice while it traverses a template. A consumer that traverses a template of the dataset itself, without Weft's runner, reads every projection graph of the version holon.
- A run on the working tree reads the source tables of the ref marked current, whatever branch is checked out, and names the checked-out branch's tables in `left_out_sources` ([zwelz3/weft#285](https://github.com/zwelz3/weft/issues/285)). The MCP service has no run on the working tree, and `weft report` and `weft docs` still read recorded refs only ([zwelz3/weft#161](https://github.com/zwelz3/weft/issues/161)).
- Reports use none of the names and kinds contract 0.16.0 adds ([zwelz3/weft#268](https://github.com/zwelz3/weft/issues/268)).
- `weft sync issues` writes neither the `status` column nor the scope line.

### Known defects

These are open, as in 0.0.5:

- A run of an intent on a recorded ref derives every recorded ref, so one recorded ref that holds no model, or whose derivation fails, refuses every such run ([zwelz3/weft#232](https://github.com/zwelz3/weft/issues/232)). The message does not name the ref ([zwelz3/weft#258](https://github.com/zwelz3/weft/issues/258)). A run with `--working-tree` is not refused.
- The `verification-task` intent requires a dictionary entry of the satisfying component, so it fails for a project that has no dictionary source. The service keeps no library cache unless `SYSMLV2_CACHE_DIR` is set ([zwelz3/weft#237](https://github.com/zwelz3/weft/issues/237)).
- Three inputs are skipped without a message: a source paired with a ref whose table is not committed on that ref, a source added later for an existing tag, and a missing fact whose shape is at `sh:Info` ([zwelz3/weft#243](https://github.com/zwelz3/weft/issues/243)). `weft check` and `weft validate` skip a model source that a `.gitignore` rule covers without a message too ([zwelz3/weft#264](https://github.com/zwelz3/weft/issues/264)).
- `weft intent run` writes JSON and no form a person reads at a terminal ([zwelz3/weft#250](https://github.com/zwelz3/weft/issues/250)).
- A result of `weft validate` states no source location ([zwelz3/weft#249](https://github.com/zwelz3/weft/issues/249)).
- `weft sync issues` accepts `--library` and `--deep-library-search` and reads no library ([zwelz3/weft#252](https://github.com/zwelz3/weft/issues/252)).
- A ref under review must be recorded in `weft.toml` before it can be reported ([zwelz3/weft#186](https://github.com/zwelz3/weft/issues/186)).
- `weft report --compare` does not compare ports, interfaces, connections, or documentation ([zwelz3/weft#188](https://github.com/zwelz3/weft/issues/188), R8.5).
- No test installs the Linux bindings wheel on a system with glibc 2.28 ([zwelz3/weft#236](https://github.com/zwelz3/weft/issues/236)).
- SysML permits a definition and a usage to share a short name. A name in `satisfy … by` that both hold resolves to the one declared first ([zwelz3/weft#160](https://github.com/zwelz3/weft/issues/160), [zwelz3/weft#198](https://github.com/zwelz3/weft/issues/198)).

### Pinned dependencies

The pins are unchanged from 0.0.4 and 0.0.5:

- sysml-toolkit 0.13.0 at commit `c8d256bdf6638d3f867e61850df332da43a0f9e9`, built with the eight patches of `toolkit/patches/` applied (decisions 0002 and 0011). The bindings' local version label, `BINDINGS_LOCAL_VERSION`, is `weft.8`.
- The SysML v2 standard library, `sysml.library` of SysML-v2-Release at commit `de1070ae8e79c21532b8004fc663d47b35d0e9fa`.
- holonic 0.9.0 (`holonic==0.9`), from PyPI.

### Installing

The release's assets are Weft's wheel and source distribution and one bindings wheel per platform:

- `mdd_weft-0.0.6-py3-none-any.whl`
- `mdd_weft-0.0.6.tar.gz`
- `sysmlv2-0.13.0+weft.8-cp39-abi3-manylinux_2_28_x86_64.whl`
- `sysmlv2-0.13.0+weft.8-cp39-abi3-win_amd64.whl`
- `sysmlv2-0.13.0+weft.8-cp39-abi3-macosx_11_0_arm64.whl`

`docs/installation.md` gives the commands. Installing the two wheels takes no compiler. The platforms, the glibc floor of 2.28, and the Python versions 3.11, 3.12, and 3.13 are those of 0.0.5.

Neither `mdd-weft` nor `sysmlv2` is on PyPI, and the names `weft` and `sysmlv2` there belong to unrelated projects. What an installation reads from the network is unchanged from 0.0.5, and an environment that mirrors packages mirrors each:

- Weft's dependencies from PyPI, with their own dependencies: `holonic==0.9`, `pyshacl>=0.25`, and `rdflib>=7.4,<8`, and `mcp>=2.3,<3` with the extra `mcp`. The requirements are those of 0.0.5. An index that proxies PyPI is given the exact versions `mdd-weft==0.0.6` and `sysmlv2==0.13.0+weft.8`, because neither name is Weft's on PyPI.
- The standard library, which `weft library install` fetches with git from `https://github.com/Systems-Modeling/SysML-v2-Release`. A copy of `sysml.library` at the pinned commit, named by `--library` or `WEFT_SYSML_LIBRARY`, replaces the command.
- GitHub's REST API, for `weft sync issues` only.

`weft intent run` makes no network request, with a ref and with `--working-tree`.

## [0.0.5] - 2026-12-22

0.0.5 is a pre-alpha release. `docs/SPEC.md` (status `draft`) states which requirements it implements. The graph contract in `docs/graph-contract.md` is at version 0.15.4, where 0.0.4 shipped 0.15.2, and is a draft. Both increments between them are additive. Every IRI under `https://example.org/weft/`, the namespace of Weft's vocabularies, shapes, and shipped intent, is a draft until [zwelz3/weft#15](https://github.com/zwelz3/weft/issues/15) chooses the domain.

### Changes a script or a program can notice

A script that worked with 0.0.4 can see these differences. The exit statuses that change are those of a refused standard library directory, the first two items.

- A directory given as the standard library that does not hold it is refused before the toolkit runs. The directory is the one `--library`, `WEFT_SYSML_LIBRARY`, or the per-user directory gives, and it is refused when `ScalarValues.kerml` or `SysML.sysml` is not found in it or below it. The command writes `weft: the standard library directory DIR does not hold the SysML v2 standard library: no ScalarValues.kerml or SysML.sysml is at or below it`, followed by `; run weft library install to complete it` for the per-user directory. `weft check` and `weft validate` exit with 2, and `weft report`, `weft docs`, `weft mcp`, and `weft library path` with 1. In 0.0.4 `weft check` reported each library name as an unresolved reference and exited with 1, `weft validate` exited with 2 on the unresolved references, `weft mcp` started, and `weft library path` printed the directory. A model that needs no library, such as `package N { part def A; }`, passed `weft check` and `weft validate` in 0.0.4 with an empty directory, and both commands now exit with 2. `weft report` and `weft docs` exited with 0 for that model in 0.0.4 and now exit with 1. `weft check --json` then writes no JSON.
- The library's two files are looked for in the directory and at most eight levels below it. In 0.0.4 a library at any depth was read. A directory whose library is deeper is refused, and the message ends with `is in it or at most 8 levels below it; give --deep-library-search or set WEFT_SYSML_LIBRARY_DEEP_SEARCH=1 to search below that`. With the option or the variable, a command that searches below the eighth level writes one line on standard error first, `weft: the search of DIR for the standard library is not limited in depth and can take minutes in a large directory`.
- `weft report --json` gives the state of an issue in two fields. An issue closed as completed held `"state": "closed: completed"` in 0.0.4 and holds `"state": "closed"` and `"state_reason": "completed"` in 0.0.5. `state` is `open`, `closed`, or `not synchronized`, or `null` for a ref that is paired with no issue snapshot, as in 0.0.4, and `state_reason` is left out when the snapshot gives no reason. The Markdown report still writes `closed: completed`, and so do the `added` and `removed` texts of a comparison's JSON.
- The Markdown of `weft report --compare` separates the values of a changed column with `<br>`, where 0.0.4 wrote a comma: `Text: +new, dry<br>-old, wet`.
- `index.md`, written by `weft docs`, says `Entries of the gap analysis: N.` where 0.0.4 wrote `Gaps: N.` A project that commits the pages sees that file change.
- The commands that derive a model, `weft validate`, `weft report`, and `weft docs`, report the sources that do not parse before any unresolved reference, each with its line and column: `weft: sources that do not parse: lib.sysml:3:15: MESSAGE`. In 0.0.4 a parse error in a package that another file imports was reported as `weft: unresolved references: ...` in the importing file, and any other as `weft: lib.sysml does not parse: MESSAGE`, without a position. The errors of the MCP tools `validate` and `run_intent` change in the same way, and so does the text that `describe_element` gives in `notes` when a derivation fails. `weft check` is unchanged.
- The column of an unresolved reference on which a derivation stops counts characters, as `weft check` counts them. In 0.0.4 it counted UTF-8 bytes, so the two differ on a line that holds a character outside ASCII before the reference. The MCP tools that give the message give the new column.
- The text output of `weft validate` names an element that has no short name and no qualified name by what it is and the element it annotates, such as `Component metadata of CMP-1`, or by its owner when it annotates none, such as `RequirementUsage of Pumps`. When the owner has a name and is not one of the annotated elements, it follows in parentheses, as in `Component metadata of CMP-1, Pumps::valve (in BOX)`. 0.0.4 wrote the element's IRI, and 0.0.5 writes it only when none of the annotated elements, or the owner of an element that annotates none, has a name.
- The text output of `weft validate` has no `value:` line when the value is the result's focus element. The output of `weft validate --json` is unchanged in both cases.
- A text of a finding ends only at a line feed, a carriage return, or both. In 0.0.4 it also ended at U+000B, U+000C, U+001C to U+001E, U+0085, U+2028, and U+2029, and ` (and N more)` stood for the rest. 0.0.5 writes those characters as `\xNN` or `\uNNNN` and keeps the text after them. The change applies to `weft check`, `weft validate`, and the line on standard error with which a command that cannot run ends.
- `weft validate`, `weft report`, and `weft docs` still stop at the first requirement short name declared twice, and the line says more. When it counts further collisions of the working tree, it ends with `(and N more); weft check lists each one in the working tree`. On a recorded ref it begins with the ref and its commit, `weft: refs/heads/main at COMMIT: requirement short names declared twice: `.
- `weft validate REF`, and the MCP tool `validate` given a ref, begin the message for a ref without a model with `REF holds no model: `, as `weft report` and `weft docs` do.
- Outside a git repository, a command that finds no `weft.toml` writes `weft: no weft.toml in DIR, which is not in a git working tree; run git init and then weft init to write one, or give --configuration`. 0.0.4 named `weft init` alone, which then refused the directory.
- The message on a `closed` list that names no `[source.<name>]` table, or that names a recorded ref, ends with the choices: `; the source tables of this file are ['results-1', 'tests-main']`, or `; this file has no source table`.
- The message on an `[intent.<name>]` table that names no intent is `FILE: intent."NAME" names neither an intent Weft ships nor one of the project's; the intents Weft ships are ['verification-task'], and project.intents is not set`. 0.0.4 wrote `intent."NAME" names no intent Weft ships; the intents are ['verification-task']`, after deriving every ref in `weft report` and `weft docs`, which now refuse the table before they derive one.
- The outputs of the MCP tools `list_intents` and `run_intent` gain the field `origin`, `shipped` or `project`. The findings of a run are sorted by severity, focus element, path, message, and shape, where 0.0.4 gave them in the order in which the validation returned them.
- `weft --help` begins with `Check, validate, report on, and document a SysML v2 model kept in git.`, and `weft sync --help` states that a table whose `kind` is not `issue` is left as it is.
- In Python, `focus_element` moves from `weft.service` to `weft.runner`, and `weft.runner.selected_ref` replaces `weft.service.recorded_ref`. Both raise `weft.runner.RunError`, a `ValueError`, where the service's functions raised `ServiceError`. `weft.service.validate` and `weft.service.run_intent` raise `RunError` too for a ref that is not recorded, and `run_intent` for an intent the model does not offer and for a focus that is missing or names no element. `RunError` is not a `ServiceError`, so a caller that catches `ServiceError` for these no longer catches them. `name_segments`, `unescaped`, `NAME_ESCAPES`, and `QUALIFIED_NAME_SEGMENT` move from `weft.service` to `weft.runner` as well. `weft.intent.read_shapes` takes a fourth argument, `namespace`, and `weft.intent.IntentDefinition` gains the fields `iri` and `working_tree`. `weft.standard_library.resolve` raises `LibraryError` for a directory that does not hold the library. `weft.report.issue_states` returns a pair of the state and the reason for each issue, and `weft.report.Link` gains the last field `state_reason`. `weft.runner.IntentRun` gains the field `origin` after `intent`, so a program that reads its fields by position changes.

### Project intents

A project defines intents of its own as extensions of Weft for its own validation. They are not a part of Weft (decision 0010, Project intents; R7.9 to R7.13), and the project writes, tests, and maintains them. [docs/guide/project-intents.md](https://github.com/zwelz3/weft/blob/v0.0.5/docs/guide/project-intents.md) defines, runs, and tests one, and [docs/holons-and-intents.md](https://github.com/zwelz3/weft/blob/v0.0.5/docs/holons-and-intents.md) explains holons, intents, and the rules of a definition to a reader new to all three.

- The key `intents` of the `[project]` table names the directory of the project's intents, as a path from the top level of the repository, and an `[intent.<name>]` table offers one. Weft 0.0.4 refuses a `weft.toml` that states the key.
- A definition is the directory `NAME/`, with `intent.toml` and `shape.ttl`, and the CONSTRUCT queries in the directory `queries/` beside it. `intent.toml` states the graph contract's version (`contract`), a label, the focus shape, the query that reads the model, and one query for each adapter it reads. A query is a file of the project's `queries/`, or one Weft ships, written `{ shipped = "test-inventory.rq" }`. The files are read from the working tree, and git must track each of them.
- Weft refuses a definition whose shape graph or shapes are outside `{project base}intent/{name}`, one that requires at Violation severity a term no query of the intent constructs, and one with a query that holds a `FROM` clause, a `FROM NAMED` clause, or a `SERVICE` pattern. The error names the intent and the file.
- `weft intent run INTENT REF --focus FOCUS` runs a shipped intent or one of the project's on a recorded ref and a focus element, given by its short name, its qualified name, or its IRI. It writes one JSON object with the fields of the MCP tool `run_intent`. It exits with 0 when the run passes, and with 1 when a result is at Violation or the configuration closes an input the run reads. When the run cannot start, it exits with 1, writes the reason on standard error, and writes nothing on standard output. The command line parser's own errors exit with 2. The option `--json` is accepted and changes nothing the command writes.
- `weft.runner.run_in_checkout` makes the same run from Python, for a project's test suite, and raises the error the command writes. The command and the MCP tool `run_intent` both call it. A directory given to it as `library` is searched for the library's files at every depth, without the line on standard error, and without one the limit of eight levels holds.
- `list_intents` and `run_intent` list and run a project's intents as they do shipped ones, and `origin` tells the two apart. The provenance of a run of a project's intent states the commit `HEAD` names and whether the definition's files differ from it.
- `models/profile-corpus/` defines the intent `issue-status`, which collects the issues that track a requirement, with their titles and states, and the names of its tests.

A problem with a project's own intents never stops `weft check`, `weft validate`, or, in a project that sets the `intents` key, a run of an intent Weft ships. These calls refuse one:

| Problem | `weft report`, `weft docs` | Run of a shipped intent | Run of a project's intent | `list_intents` |
|---|---|---|---|---|
| The `intents` value is no path or names no directory | Refused only when a table names no shipped intent | Not affected | Refused | Refused |
| A table's name is both a shipped intent's and a directory's | Not affected | Not affected | Refused | Refused |
| A definition breaks a rule | Not affected | Not affected | Its own run is refused, and no other | Refused |
| A table names neither a shipped intent nor a directory | Refused | Not affected | Refused | Refused |
| A table names no shipped intent, and the `intents` key is not set | Refused | Refused | Refused | Refused |

A `weft.toml` that is invalid still stops every command that reads its settings from the file. An `intents` value that is not a string, and a `closed` list that names no `[source.<name>]` table, make the file invalid.

Two limits concern an intent written now:

- Its shapes and queries name Weft's vocabularies by their draft IRIs. When [zwelz3/weft#15](https://github.com/zwelz3/weft/issues/15) is decided, those IRIs change, and the project changes them in the intent's files.
- Weft reads an intent whose `contract` has the major and minor version of the installed contract and a patch version not later than the installed one. The rule for a contract at 1.0 or later is deferred to the criteria for 1.0 (decision 0010). A project that defines intents pins the Weft release it installs.

### Commands

- `weft check`: the refusals and the line ends above. Its findings and its JSON are otherwise unchanged.
- `weft validate`: the refusals, the parse errors, the labels, the `value:` lines, and the line ends above. The schema of its JSON is unchanged.
- `weft report`: the issue state in JSON, the separator of a comparison, and the refusals above. It offers no project intent and reads no definition of one.
- `weft docs`: the line of `index.md` and the refusals above.
- `weft intent run` is new (Project intents above).
- `weft mcp`: it does not start with a directory that does not hold the library. `run_intent` and `list_intents` change as above, and the description of `validate` names the profile's shapes beside the project's policy shapes. No tool is added.
- `weft library path` refuses a directory that does not hold the library. `weft library install` is unchanged, and it completes a per-user directory that lacks one of the two files.
- `weft sync issues` and `weft init` write what they wrote in 0.0.4. `weft sync issues` accepts `--deep-library-search`, which has no effect there.
- `--deep-library-search` is new on every command that takes `--library`. `WEFT_SYSML_LIBRARY_DEEP_SEARCH` with the value `1` does the same for every command that reads the library, `weft library path` and a `weft mcp` that a client starts among them.

### Profile

The profile package, its shapes, and the report queries are unchanged from 0.0.4.

### Bindings

- The bindings are unchanged from 0.0.4: sysml-toolkit 0.13.0 at commit `c8d256bdf6638d3f867e61850df332da43a0f9e9` with the eight patches of `toolkit/patches/`, under the version `0.13.0+weft.8`. An installation that holds that version from the 0.0.4 release upgrades with Weft's wheel alone. The three bindings wheels of this release are new builds of that source under the file names of the 0.0.4 assets, and their hashes differ from those files, because each build writes a serial number and a time into the wheel's CycloneDX file. A mirror or a lock file that holds the 0.0.4 bindings files keeps them.
- Weft does not check the version of the installed bindings, so an upgrade from 0.0.3 also installs the `0.13.0+weft.8` wheel ([zwelz3/weft#236](https://github.com/zwelz3/weft/issues/236)).

### Graph contract

The contract is at version 0.15.4. It carries two increments since 0.15.2, the version 0.0.4 implements. Both are additive, so a graph derived with 0.0.4 needs no migration.

- 0.15.3 adds the key `intents` of the `[project]` table, and states that an intent with a query that holds a `FROM` clause, a `FROM NAMED` clause, or a `SERVICE` pattern is refused. No query Weft ships holds one.
- 0.15.4 adds the IRI pattern of a project's intent, `{project base}intent/{name}` with its shapes under `{project base}intent/{name}/`, the key `contract` of a project's `intent.toml`, and the terms `mdl:definitionHead`, `mdl:definitionHeadNamesCommit`, and `mdl:definitionDiffersFromHead`. Only the provenance record of a run of a project's intent holds the three terms.

Each version holon's context records `mdl:weftVersion` and `mdl:profileVersion` as `0.0.5`. `weft.vocabulary.CONTRACT_VERSION` holds the contract's version.

### Specification and decisions

- R7.9 to R7.13, project intents, which 0.0.4 listed as `not-started`, are `verified`. One acceptance criterion of R7.9 is amended: a table whose name both a shipped intent and a directory of the project have refuses `list_intents` and a run of a project's intent, and a run by that name runs the shipped intent.
- Decision 0010 is amended with what is built of project intents and with the maintainer's ruling that a problem with a project's own intents never stops what Weft ships.
- Decision 0021 is amended for the refusal of a directory that does not hold the standard library, the limit of eight levels, and the option and the variable that lift it.

### Documentation

- `docs/holons-and-intents.md` and `docs/guide/project-intents.md` are new (Project intents above).
- `docs/installation.md` names the three places a command finds the standard library in, git as a requirement, the toolkit's per-user library cache, and an installation in an environment without pip. The check of an installation prints the bindings' local version label.
- `docs/guide/reporting.md` describes `--compare`, `docs/guide/troubleshooting.md` the short name declared twice and the `closed` list, and `docs/guide/agent.md` the `[intent.<name>]` tables, the dictionary source `verification-task` needs, and the setting `SYSMLV2_CACHE_DIR` that turns on the library cache of `weft mcp`.

### Release process

- `RELEASING.md` is the checklist of a release, from its scope to an installation from its assets.
- CI's job `release-tag` runs `scripts/check_release_tag.py` at the start of a tag's run. It fails when the tag is not `v` and the package's version, when the newest released heading of `CHANGELOG.md` is another version, or when the commit is not the one of `main` that adds that heading. `release-assets` needs the job, so a wrong tag creates and changes no release.

### Requirements this release does not implement

These items of `docs/SPEC.md` are `not-started`:

- R1.5, a test that every run resolves shapes, vocabularies, and libraries with no network request. The commands make none except the two named under Installing, and no test asserts it for every run.
- R4.3, the alignment axioms in `ontology/weft-profile-alignment.ttl`.
- R7.2, the verification status intent.
- R8.3, the architecture maturity measures.
- R8.5, the comparison of architecture elements between two refs.
- R11.1 to R11.4, the toolkit identity patch series. The toolkit's identifier of an element therefore changes when the element or an element that owns it is renamed, and an IRI minted from the identifier changes with it. A requirement or concern with a declared short name is minted from that name.
- R12.1 and R12.2, the OWL export and the derived SHACL shapes for instance data.

These items are `in-progress`, as in 0.0.4:

- R2.5, the representation of ordered properties other than `ownedRelationship`.
- R3.2, one definition of the namespace of every vocabulary term.
- R9.1, the service's capture tools. `lint` is not offered ([zwelz3/weft#126](https://github.com/zwelz3/weft/issues/126)).
- R10.1, the command line's tool surface. `lint`, `describe_element`, `list_members`, `apply_transformation`, and `render_view` have no command. All but `lint` are reached through `weft mcp`.

R9.3, `list_intents` and `run_intent`, is `implemented` and not yet `verified`, as in 0.0.4.

### Known defects

- Three inputs are skipped without a message: a source paired with a ref whose table is not committed on that ref, a source added later for an existing tag, and a missing fact whose shape is at `sh:Info` ([zwelz3/weft#243](https://github.com/zwelz3/weft/issues/243)).
- The `verification-task` intent requires a dictionary entry of the satisfying component, so it fails for a project that has no dictionary source. Such a project can define an intent of its own. The tools `check` and `validate` of `weft mcp` took three to four times as long as the commands on the one small model measured, because the service keeps no library cache unless `SYSMLV2_CACHE_DIR` is set ([zwelz3/weft#237](https://github.com/zwelz3/weft/issues/237)).
- A run of an intent derives every recorded ref and skips none, so one recorded ref that holds no model, or whose derivation fails, refuses every run, whichever ref the run names ([zwelz3/weft#232](https://github.com/zwelz3/weft/issues/232)).
- `weft intent run` writes JSON and no form a person reads at a terminal ([zwelz3/weft#250](https://github.com/zwelz3/weft/issues/250)).
- A result of `weft validate` states no source location ([zwelz3/weft#249](https://github.com/zwelz3/weft/issues/249)).
- `weft sync issues` accepts `--library` and `--deep-library-search` and reads no library ([zwelz3/weft#252](https://github.com/zwelz3/weft/issues/252)).
- A ref under review must be recorded in `weft.toml` before it can be reported ([zwelz3/weft#186](https://github.com/zwelz3/weft/issues/186)).
- `weft report --compare` does not compare ports, interfaces, connections, or documentation ([zwelz3/weft#188](https://github.com/zwelz3/weft/issues/188), R8.5).
- `weft check` and the MCP `check` tool fail on a `weft.toml` that is not UTF-8, where they fall back to grouping by library package for a configuration that is invalid or missing ([zwelz3/weft#231](https://github.com/zwelz3/weft/issues/231)).
- No test installs the Linux bindings wheel on a system with glibc 2.28. The floor rests on the wheel's symbol versions, of which the highest is `GLIBC_2.28`, and on `auditwheel` ([zwelz3/weft#236](https://github.com/zwelz3/weft/issues/236)).
- SysML permits a definition and a usage to share a short name. A name in `satisfy … by` that both hold resolves to the one declared first. When that is the definition, `weft check` reports the claim, and the claim cannot name the usage by that name ([zwelz3/weft#160](https://github.com/zwelz3/weft/issues/160), [zwelz3/weft#198](https://github.com/zwelz3/weft/issues/198)).

### Pinned dependencies

The pins are unchanged from 0.0.4:

- sysml-toolkit 0.13.0 at commit `c8d256bdf6638d3f867e61850df332da43a0f9e9`, built with the eight patches of `toolkit/patches/` applied (decisions 0002 and 0011).
- The SysML v2 standard library, `sysml.library` of SysML-v2-Release at commit `de1070ae8e79c21532b8004fc663d47b35d0e9fa`.
- holonic 0.9.0 (`holonic==0.9`), from PyPI.

### Installing

The release's assets are Weft's wheel and source distribution and one bindings wheel per platform:

- `mdd_weft-0.0.5-py3-none-any.whl`
- `mdd_weft-0.0.5.tar.gz`
- `sysmlv2-0.13.0+weft.8-cp39-abi3-manylinux_2_28_x86_64.whl`
- `sysmlv2-0.13.0+weft.8-cp39-abi3-win_amd64.whl`
- `sysmlv2-0.13.0+weft.8-cp39-abi3-macosx_11_0_arm64.whl`

`docs/installation.md` gives the commands. Installing the two wheels takes no compiler. The platforms, the glibc floor of 2.28, and the Python versions 3.11, 3.12, and 3.13 are those of 0.0.4.

Neither `mdd-weft` nor `sysmlv2` is on PyPI, and the names `weft` and `sysmlv2` there belong to unrelated projects. What an installation reads from the network is unchanged from 0.0.4, and an environment that mirrors packages mirrors each:

- Weft's dependencies from PyPI, with their own dependencies: `holonic==0.9`, `pyshacl>=0.25`, and `rdflib>=7.4,<8`, and `mcp>=2.3,<3` with the extra `mcp`. The requirements are those of 0.0.4, and the 0.0.4 entry below names the distributions they resolved to at that release. An index that proxies PyPI is given the exact versions `mdd-weft==0.0.5` and `sysmlv2==0.13.0+weft.8`, because neither name is Weft's on PyPI.
- The standard library, which `weft library install` fetches with git from `https://github.com/Systems-Modeling/SysML-v2-Release`. A copy of `sysml.library` at the pinned commit, named by `--library` or `WEFT_SYSML_LIBRARY`, replaces the command.
- GitHub's REST API, for `weft sync issues` only.

`weft intent run` makes no network request.

## [0.0.4] - 2026-12-21

0.0.4 is a pre-alpha release. `docs/SPEC.md` (status `draft`) states which requirements it implements. The graph contract in `docs/graph-contract.md` is at version 0.15.2, where 0.0.3 shipped 0.14.0, and is a draft. Two of the three increments between them are not additive, and the section on the graph contract below states which graphs derived with 0.0.3 change. The projection vocabulary's namespace, `https://example.org/weft/projection-vocab#`, is still a draft namespace (OQ15).

### Commands

- `weft check` reports a requirement, requirement definition, concern, or concern definition whose declared short name an earlier one declares under the same base, because the derivation mints both as `requirement/{short name}`. The finding is an `error` of stage `context` and rule `weft-requirement-short-name`, located at the later declaration, and its message names both declarations. The short-name check runs only when every source parses. A requirement is grouped under the base of its nearest library package, or under the project's base when no library package owns it, so two library packages configured with one base collide with each other. In 0.0.3 such a model passed `weft check`, and its derivation failed with an error that named no source location.
- When `--sources` and `--profile` or `--no-profile` give the model settings and `weft.toml` is invalid or cannot be read, `weft check` groups the requirements of each library package only, and writes one line on standard error, `weft: requirement short-name collisions were checked within each library package only, because the configuration could not be read: REASON`. `weft check --json` writes the line too and adds the key `notes`, which holds that note, or an empty list. Without those options the command reads the model settings from `weft.toml` and exits with 2 when it cannot.
- `weft check` reports a `satisfy … by` target that does not name a feature, such as a part definition that shares its short name with a part usage, as `A feature reference expression must name a feature [validateFeatureReferenceExpressionReferentIsFeature]` at the target. The finding comes from the toolkit (Bindings below). A model that passed `weft check` in 0.0.3 can fail it in 0.0.4 on either new finding.
- `weft validate`, `weft report`, and `weft docs` stop on a requirement short name declared twice under one base. They write one line on standard error, `weft: requirement short names declared twice: path:line:column: error: MESSAGE`, for the first collision, followed by ` (and N more)` when there are more. `weft check` writes one line per collision ([zwelz3/weft#235](https://github.com/zwelz3/weft/issues/235)).
- `weft check` and `weft validate` write each source path, element name, message, shape, result path, value, and Info text that a project's files give as one line on standard output. A line break, or another character that Python's `str.splitlines` treats as one (U+001C to U+001E, U+0085, U+2028, and U+2029 among them), ends the text written, and ` (and N more)` follows it. They write each other control character but tab as `\xNN`, and each bidirectional control (U+061C, U+200E, U+200F, U+202A to U+202E, U+2066 to U+2069) and each lone surrogate as `\uNNNN`. Every command's own lines on standard error also write the bidirectional controls and each lone surrogate as `\uNNNN`, and U+2028 and U+2029 on a line that is not cut as above. In 0.0.3 standard output held these characters unescaped ([zwelz3/weft#179](https://github.com/zwelz3/weft/issues/179)).
- `weft validate REF` derives the ref without computing its projection and its report graph, which its output does not read.
- `weft report` and `weft docs` skip a recorded ref at whose commit the source patterns select no file, and write `weft: REF holds no model and was skipped: REASON` on standard error. In 0.0.3 such a ref failed every report and every documentation build of the project ([zwelz3/weft#187](https://github.com/zwelz3/weft/issues/187)). The command fails with `weft: REF holds no model: REASON` when the ref it is given, or the ref `--compare` names, holds no model.
- `weft report` lists each requirement's implementation status in a Status column and the usages it constrains in a Constrains column, and each component's constraining requirements in a Constrained by column, when the model states them with `Implementation` metadata (Profile below). The gap analysis then adds two kinds, `not-built` (Requirements not built, by constrained usage) and `built-untested` (Built requirements with no traced test). A requirement whose status is `'not-started'` or `'in-progress'` is listed under `not-built`, once for each usage it constrains or once when it constrains none, and not under `unsatisfied`. A stereotyped component that a requirement constrains is not listed as a component no requirement concerns. The JSON rows gain the fields `status` and `constrains`, and the components the field `constrained_by`, each written only when it holds a value. The report of a model that uses no `Implementation` metadata is unchanged, in Markdown and in JSON. `weft docs` writes the same columns and gap kinds on its traceability page.
- `weft report REF --compare BASE` pairs the elements of the two refs first by IRI, and then pairs an element left unpaired with the unpaired element of the other ref that holds its short name, when exactly one unpaired element of each ref holds that short name. In 0.0.3 elements were paired by IRI only, so a renamed source file listed each component declared in it as new and removed, because the toolkit's identifier of an element changes with the name of its source file ([zwelz3/weft#201](https://github.com/zwelz3/weft/issues/201)). A requirement minted from its short name keeps its IRI, and an element whose short name changes while its IRI stays is paired by its IRI.
- The comparison states what it covers: requirements, components, and gaps, and not other architecture elements such as ports, interfaces, and connections. When exactly one of the two refs has an issue snapshot paired with it, the comparison leaves out the issue states and the gaps computed from them, and when exactly one has a test inventory, the inventory states, the tags, and the gaps computed from them, `closed-issues` included. The Markdown states each such omission in a sentence. The JSON of `--compare --json` holds, under `comparison`, the key `scope`, the sentence that states what the comparison covers, and the key `incomparable`, a list of `{"column": "issues" | "tests", "ref": REF, "gaps": [KIND, ...]}` that is empty when nothing is left out.
- `weft mcp`: the `check` tool reports the requirement short-name finding, and its output gains the field `notes`, a list of statements about how the check ran that do not change `passed`. `notes` holds the note above when the server is started with `--sources` and `--profile` or `--no-profile` and the configuration cannot be read, and is empty otherwise. The `validate` and `run_intent` tools refuse a model with a requirement short name declared twice under one base, and `describe_element` gives the collision message in its `notes`. The `validate` tool derives a recorded ref without its projection, as `weft validate REF` does.
- `weft sync issues` writes a snapshot only for each `[source.<name>]` table of the adapter `issues` whose key kind is `issue`, which it is when the table states no `kind`. The snapshot's header names the column `key` where 0.0.3 wrote `number`. Weft 0.0.3 refuses a snapshot whose header names `key` and not `number` (`the header has no column number`), so a snapshot written by 0.0.4 is not read by 0.0.3. A snapshot whose keys are all digits is read by 0.0.3 again when its header names `number` in place of `key`.
- The issue adapter reads a snapshot whose keys are not numbers. A snapshot names its keys in the column `key`, any text but the empty one, and a header that names `number` is read as 0.0.3 read it. A `[source.<name>]` table of the adapter `issues` accepts the key `kind`, the key kind its keys resolve under, so a snapshot of another issue system, written by a project's own synchronization step, gives the state of the issues a key such as `ticket:PROJ-123` names. A `kind` other than `issue` is refused when its key kind has no base, has the `identifier` `pytest-node-id`, or has the base of a key kind another source table's adapter mints its records under. A ref pairs with two issue snapshots only when their key kinds resolve to different bases.
- `weft init` and `weft library` are unchanged.
- Every subcommand runs with the cyclic garbage collector's thresholds set to `(100000, 50, 100)`, and the thresholds in force before are restored when it returns. Importing `weft` does not change them.
- The report queries `case-subjects.rq`, `verification-methods.rq`, and `verification-cases.rq` test a node's class with `FILTER EXISTS`, so rdflib no longer enumerates the product of two class populations. Each query returns the triples it returned in 0.0.3. `weft docs` builds the graph its pages read by adding each of the three graphs to one graph once, where 0.0.3 copied the normative graph twice.

### Profile

- `WeftProfile` defines the enumeration `ImplementationKind`, with the literals `'not-started'`, `'in-progress'`, `implemented`, and `verified`, and the metadata definition `Implementation`, with the features `status : ImplementationKind[0..1]` and `constrains : SysML::Usage[0..*]` (decision 0024, proposed; R4.7 and R4.8). `Implementation` applies to a requirement or concern usage, and the toolkit's check rejects it on another element. `constrains` takes package-level usages and feature chains that start at one, and states no `satisfy` claim.
- The report graph reads the metadata into `proj:implementationStatus`, whose value is one of `proj:notStarted`, `proj:inProgress`, `proj:implemented`, and `proj:verified`, and `proj:constrains`, whose value is the usage a reference names or the feature a chain ends at.
- The shape `wsh:ImplementationValueShape`, at Violation severity, requires each `status` value to reference an `ImplementationKind` literal, at most one status across the `Implementation` usages of one requirement, and each `constrains` value to reference a usage of the derived graph. It requires neither feature. The shape `wsh:ImplementationDefinitionValueShape`, at Warning severity, reports a specialization of `Implementation` that binds a value, which the report does not read.
- The names `ImplementationKind` and `Implementation` reach every package that imports `WeftProfile::*`. A model that declares its own member of either name and imports both its own package and `WeftProfile::*` by wildcard fails the toolkit's check with `ambiguous reference` at each unqualified use, until it removes its declaration or qualifies each use.

### Bindings

- sysml-toolkit stays at 0.13.0, commit `c8d256bdf6638d3f867e61850df332da43a0f9e9`. The patch series in `toolkit/patches/` holds eight patches in place of four, and the release's bindings wheels carry the local version label `weft.8` (`BINDINGS_LOCAL_VERSION` in `.github/workflows/ci.yml`), so their version is `0.13.0+weft.8`. Patches `0001` to `0004` change only in the numbering of their subjects.
- Weft 0.0.4 does not check the version of the installed bindings. With the 0.0.3 bindings (`0.13.0+weft.4`) it runs without the `satisfy … by` finding and drops `/*` from comment bodies, so an installation that upgrades Weft also installs the `0.13.0+weft.8` wheel. `pip show sysmlv2` prints the local version label, and `sysmlv2.__version__` does not ([zwelz3/weft#236](https://github.com/zwelz3/weft/issues/236)).
- Patches `0005` and `0006` make the toolkit's check apply `validateFeatureReferenceExpressionReferentIsFeature` to the target of `satisfy … by`, so a target that does not name a feature is an error located at the target ([zwelz3/weft#160](https://github.com/zwelz3/weft/issues/160)).
- Patches `0007` and `0008` keep each `/*` that a comment or documentation body holds. The toolkit at the pinned commit deleted up to eight of them from a body, so `doc /* Reads src/*.py */` exported `Reads src.py` ([zwelz3/weft#159](https://github.com/zwelz3/weft/issues/159)). The characters `*/` still end a comment, and the notation has no escape for them.
- The SysML v2 standard library stays at commit `de1070ae8e79c21532b8004fc663d47b35d0e9fa` of SysML-v2-Release.
- The Linux x86_64 bindings wheel is linked with zig against glibc 2.28 and tagged `manylinux_2_28`, so it installs where glibc is 2.28 or later. The 0.0.3 wheel was tagged `manylinux_2_39` and needed glibc 2.39 or later ([zwelz3/weft#219](https://github.com/zwelz3/weft/issues/219)). `scripts/build_toolkit.py` gains the option `--manylinux`, which builds a wheel for a given glibc version on Linux.

### Graph contract

The contract is at version 0.15.2. It carries three increments since 0.14.0, the version 0.0.3 implements. A project that keeps graphs derived with 0.0.3 derives them again with 0.0.4 where the increments below change them.

- 0.15.0 is not additive (decision 0024, proposed). The profile's elements of `ImplementationKind` and `Implementation` are new in every normative graph derived with the profile, each minted under the profile's base by the existing rule. The profile's package node gains ten triples under existing terms, its `tk:ownedRelationship` list gains two cells, so the former last cell's `rdf:rest` is no longer `rdf:nil`, and the literal of the package's doc text changes. The projection vocabulary gains `proj:implementationStatus`, `proj:ImplementationStatus` with its four individuals, and `proj:constrains`, and the report graph of a model that uses the `Implementation` metadata states them. A graph derived with 0.0.3 from a model that uses the profile differs from one derived with 0.0.4 in those triples, and no IRI of a model's own elements changes. The report graph and the projection of a model that uses no `Implementation` metadata do not change.
- 0.15.1 is not additive, and the maintainer ruled it a patch increment. A `tk:body` literal keeps each `/*` of the body it is derived from (patch `0008`). A graph derived with 0.0.3 changes only where a comment or documentation body holds `/*`. No body of this repository's models, of the profile, or of the standard library at the pinned commit holds one.
- 0.15.2 is additive. The issue vocabulary adds `iss:key`, a datatype property of range `xsd:string`, emitted on every issue, and `iss:number` is emitted only on an issue whose key is ASCII digits, with the value 0.0.3 gave it. The configuration format adds the `kind` key of an issue snapshot's table, and Weft 0.0.3 refuses a `weft.toml` whose source table states `kind`. A model holon holds no `mdl:recordedRef`, portal, or version holon for a ref that `weft report` and `weft docs` skip, and no `mdl:currentRef` when that ref is the current one. A graph derived with 0.0.3 needs no migration for this increment: each triple 0.0.3 emitted from a snapshot it read is still emitted, and a derivation adds one `iss:key` triple per issue.

The contract also defines `mdl:resolvedAgainst` as the version holon a source holon is paired with, without a version increment, because no emitted triple changes.

Each version holon's context records `mdl:weftVersion` and `mdl:profileVersion` as `0.0.4`, as it records the version of every release.

The contract's entries for 0.15.0 and 0.15.2 list the changes to the Python API. Two are not compatible: `weft.adapters.ISSUE_COLUMNS` names `key` in place of `number`, and `weft.holons.refuse_two_issue_snapshots` takes triples of a source, a ref, and a configuration.

### Specification and decisions without code

These items were added or amended in `docs/SPEC.md` and the decision records, and 0.0.4 does not implement them:

- R7.9 to R7.13, project intents: intents a project defines in its own repository, the refusals of their definitions, their isolation from `check`, `validate`, `report`, and `docs`, the command `weft intent run`, and the contract version an intent states. Decision 0010 is amended for them, and OQ17 records that a project may define intents.
- R8.5, the comparison of architecture elements between two refs, for which decision 0016 and DN7 are amended to let the comparison read each ref's normative graph.

Decision 0017 is amended to state the requirement short-name finding, the field `notes`, the keys `scope` and `incomparable`, and that `run_intent` skips no recorded ref ([zwelz3/weft#232](https://github.com/zwelz3/weft/issues/232)). Decision 0013 and R5.4 are amended for issue snapshots of other key kinds, and decision 0010, R6.1, and R6.6 for the skipped ref. The code implements these.

### Requirements this release does not implement

These items of `docs/SPEC.md` are `not-started`:

- R1.5, a test that every run resolves shapes, vocabularies, and libraries with no network request. The commands make none except the two named under Installing, and no test asserts it for every run.
- R4.3, the alignment axioms in `ontology/weft-profile-alignment.ttl`.
- R7.2, the verification status intent.
- R7.9 to R7.13, project intents.
- R8.3, the architecture maturity measures.
- R8.5, the comparison of architecture elements.
- R11.1 to R11.4, the toolkit identity patch series. The toolkit's identifier of an element therefore changes when the element or an element that owns it is renamed, and an IRI minted from the identifier changes with it. A requirement or concern with a declared short name is minted from that name.
- R12.1 and R12.2, the OWL export and the derived SHACL shapes for instance data.

These items are `in-progress`:

- R2.5, the representation of ordered properties other than `ownedRelationship`.
- R3.2, one definition of the namespace of every vocabulary term.
- R9.1, the service's capture tools. `lint` is not offered ([zwelz3/weft#126](https://github.com/zwelz3/weft/issues/126)).
- R10.1, the command line's tool surface. `lint`, `describe_element`, `list_members`, `apply_transformation`, and `render_view` have no command and are reached through `weft mcp`.

R9.3, `list_intents` and `run_intent`, is `implemented` and not yet `verified`. R5.4, the issue adapter, and R8.2, the gap analysis, which 0.0.3 listed as `in-progress`, are `verified`.

### Known defects

- A ref under review must be recorded in `weft.toml` before it can be reported ([zwelz3/weft#186](https://github.com/zwelz3/weft/issues/186)).
- `weft report --compare` does not compare ports, interfaces, connections, or documentation ([zwelz3/weft#188](https://github.com/zwelz3/weft/issues/188), R8.5).
- `run_intent` derives every recorded ref and skips none, so one recorded ref that holds no model, or whose derivation fails, refuses every run, whichever ref the run names ([zwelz3/weft#232](https://github.com/zwelz3/weft/issues/232)).
- `weft check` and the MCP `check` tool fail on a `weft.toml` that is not UTF-8, where they fall back to grouping by library package for a configuration that is invalid or missing ([zwelz3/weft#231](https://github.com/zwelz3/weft/issues/231)).
- The `verification-task` intent requires a dictionary entry of the satisfying component, so `run_intent` fails it for a project that has no dictionary source ([zwelz3/weft#237](https://github.com/zwelz3/weft/issues/237)).
- No test installs the Linux bindings wheel on a system with glibc 2.28. The floor rests on the wheel's symbol versions, of which the highest is `GLIBC_2.28`, and on `auditwheel` ([zwelz3/weft#236](https://github.com/zwelz3/weft/issues/236)).
- SysML permits a definition and a usage to share a short name. A name in `satisfy … by` that both hold resolves to the one declared first. When that is the definition, `weft check` reports the claim, and the claim cannot name the usage by that name ([zwelz3/weft#160](https://github.com/zwelz3/weft/issues/160), [zwelz3/weft#198](https://github.com/zwelz3/weft/issues/198)).

### Pinned dependencies

- sysml-toolkit 0.13.0 at commit `c8d256bdf6638d3f867e61850df332da43a0f9e9`, built with the eight patches of `toolkit/patches/` applied (decisions 0002 and 0011). The release's bindings wheels have the version `0.13.0+weft.8`.
- The SysML v2 standard library, `sysml.library` of SysML-v2-Release at commit `de1070ae8e79c21532b8004fc663d47b35d0e9fa`.
- holonic 0.9.0 (`holonic==0.9`), from PyPI.

### Installing

The release's assets are Weft's wheel and source distribution and one bindings wheel per platform:

- `mdd_weft-0.0.4-py3-none-any.whl`
- `mdd_weft-0.0.4.tar.gz`
- `sysmlv2-0.13.0+weft.8-cp39-abi3-manylinux_2_28_x86_64.whl`
- `sysmlv2-0.13.0+weft.8-cp39-abi3-win_amd64.whl`
- `sysmlv2-0.13.0+weft.8-cp39-abi3-macosx_11_0_arm64.whl`

`docs/installation.md` gives the commands. Installing the two wheels takes no compiler. Weft runs on Python 3.11, 3.12, and 3.13.

The Linux wheel installs where glibc is 2.28 or later, such as Debian 10, Ubuntu 20.04, Ubuntu 22.04, Debian 12, and Ubuntu 24.04, and in a WSL distribution of any of them. Linux on ARM, macOS on Intel, and a Linux system with an older glibc build the bindings from a checkout.

Neither `mdd-weft` nor `sysmlv2` is on PyPI, and the names `weft` and `sysmlv2` there belong to unrelated projects. An installation from the release's wheels still reads three things from the network, and an environment that mirrors packages mirrors each:

- Weft's dependencies from PyPI, with their own dependencies: `holonic==0.9`, `pyshacl>=0.25`, and `rdflib>=7.4,<8`, unchanged from 0.0.3. On Python 3.11 to 3.13 on Linux these resolve to nine distributions, each with a wheel that needs no compiler: `holonic`, `html5rdf`, `owlrl`, `packaging`, `prettytable`, `pyparsing`, `pyshacl`, `rdflib`, and `wcwidth`. The extra `mcp` adds `mcp>=2.3,<3` and its dependencies, 28 more distributions on those Python versions, of which `cffi`, `cryptography`, `pydantic_core`, and `rpds-py` are compiled and have wheels for manylinux x86_64 (`cryptography` for glibc 2.28 or later). An index that proxies PyPI is given the exact versions `mdd-weft==0.0.4` and `sysmlv2==0.13.0+weft.8`, because neither name is registered on PyPI.
- The standard library, which `weft library install` fetches with git from `https://github.com/Systems-Modeling/SysML-v2-Release`. A copy of `sysml.library` at the pinned commit, named by `--library` or `WEFT_SYSML_LIBRARY`, replaces the command.
- GitHub's REST API, for `weft sync issues` only. A snapshot of another issue system is written by the project's own step, and Weft reads it from git.

The repository commits no `pixi.lock`. In a checkout, `pixi run -e dev toolkit` resolves the environment and is the intended command, and `pixi run --frozen` fails because it requires a lock file. A build of the bindings from a checkout clones `https://github.com/Open-MBEE/sysml-toolkit` and fetches the toolkit's crates.

## [0.0.3] - 2026-12-17

0.0.3 is the first release of Weft. It is a pre-alpha release, and `docs/SPEC.md` (status `draft`) states which requirements it implements. The graph contract in `docs/graph-contract.md` is at version 0.14.0 and is a draft. The projection vocabulary's namespace, `https://example.org/weft/projection-vocab#`, is a draft namespace, so graphs derived with this release are migrated when the namespace is settled (OQ15).

### Commands

Each command runs in a git repository that holds a project's SysML v2 textual notation. Without `--configuration`, a command reads the `weft.toml` in the working directory or the nearest directory above it in the git working tree.

- `weft init` writes a project's first `weft.toml` from the base and the repository IRI it is given, with a `[model]` table and the current branch as the recorded ref marked current. It invents no base and does not write over an existing file.
- `weft library install` checks out `sysml.library` of SysML-v2-Release at the pinned commit into a per-user directory, over the network. `weft library path` prints the directory a command would use: the one `--library` or `WEFT_SYSML_LIBRARY` names, then the installed one.
- `weft check [PATH ...]` checks the working tree's sources with sysml-toolkit and the standard library and writes one line per finding as `path:line:column: severity: message`, or the tool's JSON with `--json`. It exits with 0 when the check has no finding, 1 when it has one, and 2 when the command cannot run.
- `weft validate [REF]` runs the profile's SHACL shapes and the project's policy shapes over the working tree, or over a recorded ref at its commit, and writes the results by severity. A Warning does not fail the validation. The exit statuses are those of `weft check`.
- `weft report REF` renders the requirements traceability matrix and the gap analysis of a recorded ref as Markdown, or as JSON with `--json`. `--compare REF` compares the ref with a second one.
- `weft docs REF --output DIR` writes the documentation of a recorded ref as Markdown pages: an index, the traceability matrix and the gap analysis, one page per package, and the PlantUML text of the model's views. Two runs on one model write the same files.
- `weft mcp` serves a project's checkout to an MCP client over standard input and output. Its tools are `check`, `describe_element`, `list_members`, `render_view`, `validate`, `list_intents`, `run_intent`, and `apply_transformation`. It needs the extra `mdd-weft[mcp]`. Every other command runs without that extra.
- `weft sync issues` writes a snapshot of a GitHub repository's issues and pull requests into the checkout, from GitHub's REST API, for the `issues` adapter.

`weft library install` and `weft sync issues` are the commands that make network requests. Every other command, and every tool of `weft mcp`, runs without network access once the standard library is installed.

### What the package derives

- The normative graph of a project, in RDF, from sysml-toolkit's JSON, with each element's IRI minted under the base the project's `weft.toml` names (R2.1 to R2.4, R2.6).
- The projection of the normative graph into the thread's terms: requirements, components, satisfy claims with the verdict of each, and verification cases (R3.1, R3.3).
- The `WeftProfile` library package with the Component, Interface, and Process stereotypes and the trace metadata, and the SHACL shapes for the profile's rules (R4.1, R4.2, R4.4 to R4.6).
- Source holons from four adapters: an F Prime dictionary, a test inventory, JUnit XML test results, and an issue snapshot (R5.1 to R5.4). The package registers a pytest plugin whose option `--weft-inventory=PATH` writes the test inventory of a collected suite.
- One version holon per recorded ref and one model holon per project, in holonic, with membrane validation of each version holon against the policy shapes (R6.1 to R6.6).
- The intent runner and the verification task intent (R7.1, R7.3 to R7.8).

### Requirements this release does not implement

These items of `docs/SPEC.md` are `not-started`:

- R1.5, a test that every run resolves shapes, vocabularies, and libraries with no network request. The commands above make none except the two named, and no test asserts it for every run.
- R4.3, the alignment axioms in `ontology/weft-profile-alignment.ttl`.
- R7.2, the verification status intent.
- R8.3, the architecture maturity measures.
- R11.1 to R11.4, the toolkit identity patch series. The toolkit's identifier of an element therefore changes when the element or an element that owns it is renamed, and an IRI minted from the identifier changes with it. A requirement or concern with a declared short name is minted from that name.
- R12.1 and R12.2, the OWL export and the derived SHACL shapes for instance data.

These items are `in-progress`:

- R2.5, the representation of ordered properties other than `ownedRelationship`.
- R3.2, one definition of the namespace of every vocabulary term.
- R5.4, the issue adapter.
- R8.2, the gap analysis.
- R9.1, the service's capture tools. `lint` is not offered ([zwelz3/weft#126](https://github.com/zwelz3/weft/issues/126)).
- R10.1, the command line's tool surface. `lint`, `describe_element`, `list_members`, `apply_transformation`, and `render_view` have no command and are reached through `weft mcp`.

R9.3, `list_intents` and `run_intent`, is `implemented` and not yet `verified`.

### Known defects

- `weft report` and `weft docs` fail when another recorded ref holds no model ([zwelz3/weft#187](https://github.com/zwelz3/weft/issues/187)).
- A ref under review must be recorded in `weft.toml` before it can be reported ([zwelz3/weft#186](https://github.com/zwelz3/weft/issues/186)).
- `weft report --compare` shows a false Tests change and leaves out the architecture ([zwelz3/weft#188](https://github.com/zwelz3/weft/issues/188)).
- `weft check` and `weft validate` write control and bidirectional format characters from project files to the terminal ([zwelz3/weft#179](https://github.com/zwelz3/weft/issues/179)).

### Pinned dependencies

- sysml-toolkit 0.13.0 at commit `c8d256bdf6638d3f867e61850df332da43a0f9e9`, built with the four patches of `toolkit/patches/` applied (decisions 0002 and 0011). The release's bindings wheels carry the local version label `weft.4`, so their version is `0.13.0+weft.4`.
- The SysML v2 standard library, `sysml.library` of SysML-v2-Release at commit `de1070ae8e79c21532b8004fc663d47b35d0e9fa`.
- holonic 0.9.0 (`holonic==0.9`), from PyPI.

### Installing

The release's assets are Weft's wheel and source distribution and one bindings wheel per platform:

- `mdd_weft-0.0.3-py3-none-any.whl`
- `mdd_weft-0.0.3.tar.gz`
- `sysmlv2-0.13.0+weft.4-cp39-abi3-manylinux_2_39_x86_64.whl`
- `sysmlv2-0.13.0+weft.4-cp39-abi3-win_amd64.whl`
- `sysmlv2-0.13.0+weft.4-cp39-abi3-macosx_11_0_arm64.whl`

`docs/installation.md` gives the commands. Installing the two wheels takes no compiler. Weft runs on Python 3.11, 3.12, and 3.13.

The Linux wheel is tagged `manylinux_2_39`, so it installs only where glibc is 2.39 or later, such as Ubuntu 24.04. A system with an older glibc builds the bindings from a checkout, which takes a few minutes with a cold Rust build cache.

Neither `mdd-weft` nor `sysmlv2` is on PyPI, and the names `weft` and `sysmlv2` there belong to unrelated projects. An installation from the release's wheels still reads three things from the network, and an environment that mirrors packages mirrors each:

- Weft's dependencies from PyPI, with their own dependencies: `holonic==0.9`, `pyshacl>=0.25`, and `rdflib>=7.4,<8`. On Python 3.13 on Linux these resolve to nine distributions: `holonic`, `html5rdf`, `owlrl`, `packaging`, `prettytable`, `pyparsing`, `pyshacl`, `rdflib`, and `wcwidth`. The extra `mcp` adds `mcp>=2.3,<3` and its dependencies.
- The standard library, which `weft library install` fetches with git from `https://github.com/Systems-Modeling/SysML-v2-Release`. A copy of `sysml.library` at the pinned commit, named by `--library` or `WEFT_SYSML_LIBRARY`, replaces the command.
- GitHub's REST API, for `weft sync issues` only.

The repository commits no `pixi.lock`. In a checkout, `pixi run -e dev toolkit` resolves the environment and is the intended command, and `pixi run --frozen` fails because it requires a lock file.
