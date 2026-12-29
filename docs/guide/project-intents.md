# Defining an intent

An intent states the facts one task needs about one element, and a run collects them from a recorded ref or the working tree and checks that none is missing. A project defines intents of its own as extensions of Weft for its own validation. They are not a part of Weft: `weft check`, `weft validate`, `weft report`, and `weft docs` do not run them, and the project tests them itself. [Holons and intents](../holons-and-intents.md) explains the concepts and the parts of a definition.

This page defines the intent `test-evidence`, which collects a requirement's text, the tests that validate it, and their outcomes.

## Writing the definition

The definition has a directory named after the intent, and its queries are in the directory `queries` beside it. `intent.toml` connects the parts:

```{literalinclude} example/6-intent/intents/test-evidence/intent.toml
:language: toml
:caption: intents/test-evidence/intent.toml
```

`contract` states the version of the [graph contract](../graph-contract.md) the shape and the queries are written against. `version` names the query that reads the model at the selected ref. [Another query](#reading-documentation-values-and-project-metadata) reads documentation and values. `[sources]` names one query for each adapter whose files the intent reads. A string names a file of the project's `queries` directory, and `{ shipped = "test-inventory.rq" }` names a query Weft ships.

The shape states each fact as a path from the requirement:

```{literalinclude} example/6-intent/intents/test-evidence/shape.ttl
:language: turtle
:caption: intents/test-evidence/shape.ttl
```

The shape graph's IRI is the project's base followed by `intent/test-evidence`, and each shape's IRI continues it with `/` and a name. `TestNameShape` requires a test that the inventory holds. `OutcomeShape` is a Warning, so a requirement whose tests have no result yet still passes. `TextShape` requires nothing and adds the text to what a run returns.

One query reads the requirements of the model, and one reads the results of the test reports:

```{literalinclude} example/6-intent/intents/queries/validated-requirement.rq
:language: sparql
:caption: intents/queries/validated-requirement.rq
```

```{literalinclude} example/6-intent/intents/queries/results.rq
:language: sparql
:caption: intents/queries/results.rq
```

A query copies the triples of its whole input that the shape names, and the shape's paths select those of the focus element. A query file holds no comment.

A query may keep a part of its input, with a `FILTER` or a triple pattern that names a value, such as the results whose outcome is `passed`. Each test report is an input of its own, so a query does not compare two reports. A shape that requires a passed result of a test is therefore satisfied by an earlier report after a later report holds a failure of that test. `weft report` shows the latest result of each test, and an intent that asks whether a test passes does not replace it.

A query selects a trace dependency by its kind. A project that specializes the profile's `Trace` metadata (`metadata def Prerequisite :> Trace;`) gives its dependencies kinds of their own, and `proj:traceKind` links each trace dependency to the definition that annotates it. The pattern `?dependency proj:traceKind/proj:qualifiedName "PlantRequirements::Prerequisite"` therefore matches the dependencies of that kind and no others, and `proj:traceClient` and `proj:traceSupplier` give their ends. The query `models/profile-corpus/intents/queries/prerequisites.rq` of the profile corpus holds it.

A dependency written `#trace dependency a to b;` has the kind `WeftProfile::Trace`. A kind that specializes another is stated by itself, so a query that wants both names both.

The report graph names each element that declares a short name, whatever its kind and whether or not anything links to it, and links it by `proj:definition` to each definition the toolkit reports for it, declared or inherited from a feature it subsets, redefines, or references. A run on an item with no link therefore holds the item's names. An element of another kind than a requirement, a concern, a verification case, or a part usage that declares no short name is named only when a link reaches it. A definition that declares a short name is named, so a project whose queries select elements by their definition gives the definition one. A conjugated port definition, the definition of `port p : ~Plug;`, cannot declare one, so a query finds no name for it. [The graph contract](../graph-contract.md#report-graph) states every element that is named, and the intent `prerequisites` in `models/profile-corpus/intents/` uses both terms.

Every property in the path of a property shape at Violation severity must be in the `CONSTRUCT` part of one of the intent's queries, and Weft refuses the intent when one is not. A shape that states no `sh:severity` is at Violation severity. Here `TestNameShape` requires `oslc_rm:validatedBy`, which `validated-requirement.rq` constructs, and `tst:name`, which the shipped `test-inventory.rq` constructs. [The rules a definition must meet](../holons-and-intents.md#the-rules-a-definition-must-meet) lists the other rules.

## Offering the intent

`weft.toml` gains the key `intents`, which names the directory as a path from the top level of the repository, and a table that offers the intent. The rest of the file is as the earlier pages left it:

```{literalinclude} example/6-intent/weft.toml
:language: toml
:caption: weft.toml
```

Weft reads the definition and the two settings from the working tree, and git must track each file of the definition:

```console
$ git add weft.toml intents
```

## Running the intent

`weft intent run` takes the intent, a recorded ref, and the focus element by its short name, its qualified name, or its IRI. [With `--working-tree`](#running-the-intent-on-the-working-tree) in place of the ref, it reads the working tree.

This run reads `main`:

```console
$ weft intent run test-evidence main --focus REQ-1
{
  "intent": "test-evidence",
  "origin": "project",
  "ref": "refs/heads/main",
  "commit": "<results-commit>",
...
  "passed": true,
  "health": "intact",
  "findings": [],
...
  "denial": null
}
$ git commit -m "Add the test evidence intent"
```

The command writes one JSON object with the fields of the `run_intent` tool of `weft mcp`, with the option `--json` and without it. `content` holds the facts as Turtle: the requirement's text, the name of its test, and the outcome `passed`. `provenance` records what the run read: the commits of the ref and of each source, the agent, which is `weft/` followed by the package's version, and whether a file of the definition differs from the commit `HEAD` names. In this run the definition is staged and not committed, so it differs. The model is read at the commit `main` names, so this run does not see an edit of the model that is not committed.

The command takes the project options `weft report` takes. Given a ref, it derives every recorded ref, so a ref that holds no model or whose model does not derive stops every such run ([zwelz3/weft#232](https://github.com/zwelz3/weft/issues/232)). `weft report` and `weft docs` skip a ref that holds no model.

## Running the intent on the working tree

With `--working-tree` in place of a ref, `weft intent run` reads the files git tracks, with the contents the working tree holds, as `weft validate` does. An edit is therefore tested before it is committed. A second requirement is written in a file of its own, which git does not track yet:

```{literalinclude} example/6-intent/setpoint.sysml
:language: sysml
:caption: setpoint.sysml
```

```console
$ weft intent run test-evidence --working-tree --focus REQ-2
weft: 'REQ-2' is not the declared short name or qualified name of an element of the working tree, nor the IRI of one
weft: setpoint.sysml is not tracked by git and was not read
$ echo $?
1
$ weft intent run test-evidence --working-tree --focus REQ-1
weft: read the working tree; the files read are those of HEAD (<head-commit>)
weft: read the source tables paired with refs/heads/main or with no ref: results-1, tests-main
weft: setpoint.sysml is not tracked by git and was not read
{
...
  "ref": null,
  "commit": null,
...
  "passed": true,
...
  "working_tree": {
    "head": "<head-commit>",
    "differs_from_head": false,
    "changed": [],
    "untracked": [
      "setpoint.sysml"
    ],
    "paired_ref": "refs/heads/main",
    "sources": [
      "results-1",
      "tests-main"
    ],
    "branch": "refs/heads/main",
    "left_out_sources": []
  }
}
```

A run reads no file git does not track, and `untracked` lists each one the model's source patterns match, the files git ignores and those of a repository inside the working tree included. The first run names it too, because the error can come from the file that was not read. An untracked file that a `shapes` pattern matches is not listed, because a run of an intent does not evaluate the policy shapes. `git add` makes git track the file, and the run then reads it without a commit:

```console
$ git add setpoint.sysml
$ weft intent run test-evidence --working-tree --focus REQ-2
weft: read the working tree; these files differ from HEAD (<head-commit>): setpoint.sysml
weft: read the source tables paired with refs/heads/main or with no ref: results-1, tests-main
{
...
  "passed": false,
...
      "message": "No inventoried test validates the requirement."
...
    "differs_from_head": true,
    "changed": [
      "setpoint.sysml"
    ],
    "untracked": [],
...
$ echo $?
1
```

The result names no commit as the model's version. `head` is the commit `HEAD` names, and `changed` lists each file the run read that differs from it: the model's sources, `weft.toml`, the policy shapes, the files of the sources, and the files of the project's intent. The lines on standard error say the same, and `--json` leaves them out when the run completes. The object is then the only signal: `ref` and `commit` are null, and `working_tree` is present only in a run on the working tree. A command line with neither a ref nor `--working-tree`, or with both, is refused with status 2.

`provenance` states the commit `HEAD` names and whether a file differs from it on a node of this run alone, so the records of several runs can be merged.

The run reads the `[source.<name>]` tables that name the ref marked current, here `main`, and those that name no ref. A table that names a commit in `at` has its file read at that commit, and the file of any other table is read from the working tree. A run stops when git does not track that file. `sources` names the tables whose files the run read. On a branch other than `main`, `left_out_sources` names the tables of that branch, which the run did not read. Inputs that `closed` names stay closed. `sources` lists the table of a closed input too, because its file is read to build the source holon, and its content does not reach the run. The run derives no recorded ref, so it works on a branch whose model is not yet on `main`. The `run_intent` tool of `weft mcp` reads recorded refs only.

## Testing the intent

A run on an element that holds every required fact shows that the shape can be satisfied. A run on an element that lacks one shows that the message names the gap. The requirement REQ-2 of `setpoint.sysml`, which no test validates, is added in a commit of its own, which is removed at the end of this section:

```console
$ git commit -m "Add a requirement with no test"
$ weft intent run test-evidence main --focus REQ-2
{
...
  "passed": false,
  "health": "compromised",
  "findings": [
...
      "severity": "Violation",
      "shape": "https://example.org/thermostat/intent/test-evidence/TestNameShape",
      "focus_node": "https://example.org/thermostat/requirement/REQ-2",
      "path": "<http://open-services.net/ns/rm#validatedBy>/<https://example.org/weft/test-vocab#name>",
      "message": "No inventoried test validates the requirement."
...
  "content": null,
...
$ echo $?
1
$ git reset --hard HEAD~1
```

The path of a finding states which fact is absent, and its message is the `sh:message` of the shape. The findings also hold the Warning of `OutcomeShape`, and `content` is `null`, so an incomplete collection is not mistaken for a complete one.

| Exit status | Meaning |
|---|---|
| 0 | The run passed. A Warning does not fail a run |
| 1, with a JSON object on standard output | A finding is a Violation, or the run was denied because the intent's `closed` key in `weft.toml` closes an input |
| 1, with nothing on standard output | The run did not start, and standard error holds the reason |
| 2 | The command line lacks an argument or holds one the command does not take |

A definition that breaks a rule stops the run before it starts, and so does a focus that names no element of the ref:

```console
$ weft intent run test-evidence main --focus REQ-2
weft: 'REQ-2' is not the declared short name or qualified name of an element of refs/heads/main, nor the IRI of one
$ echo $?
1
```

`weft.runner.run_in_checkout` makes the same run from Python and raises the error the command writes. A project's test suite can call it:

```{literalinclude} example/6-intent/tests/test_intents.py
:language: python
:caption: tests/test_intents.py
```

```console
$ pytest -q tests/test_intents.py
...
$ git add tests/test_intents.py
$ git commit -m "Test the test evidence intent"
```

`weft.runner.run_each_in_checkout` takes a sequence of focus elements in place of one, and derives the model once for all of them. It returns a list with one entry per focus, in the order given. A focus that `run_in_checkout` refuses, because it names no element of the ref or names several, has as its entry the `weft.runner.RunError` that `run_in_checkout` raises for it, and the other runs are made. `isinstance(entry, RunError)` separates those entries from the runs.

`weft.runner.run_in_working_tree` makes the run on the working tree. It takes the arguments of `run_in_checkout` other than the ref, and the field `working_tree` of the run it returns states what it read.

A CI job that runs the test or the command needs the sysml-toolkit bindings, the standard library, and the commit of every ref `weft.toml` records.

## Reading documentation, values, and project metadata

The query `version` names reads the thread through the model: names, links, claims, and the text of requirements. The documentation of the other elements, the values of features, and the project's own metadata are in a second projection, `content`. An intent reads it when `intent.toml` names a query for it in the table `[projections]`.

This section defines the intent `maintenance`, which collects what a maintainer needs to know about a part. The part has documentation, values, two of them with a unit, and an annotation by a metadata definition of the project:

```{literalinclude} example/6-intent/maintenance.sysml
:language: sysml
:caption: maintenance.sysml
```

```{literalinclude} example/6-intent/intents/maintenance/intent.toml
:language: toml
:caption: intents/maintenance/intent.toml
```

The query `version` names reads the summary, which holds the part's short name and none of its content:

```{literalinclude} example/6-intent/intents/queries/part-names.rq
:language: sparql
:caption: intents/queries/part-names.rq
```

The query for `content` reads the content graph alone:

```{literalinclude} example/6-intent/intents/queries/part-content.rq
:language: sparql
:caption: intents/queries/part-content.rq
```

`proj:documentation` holds the text of a `doc` comment. A feature with a value is a `proj:valuedFeature` of the element that owns it. Each item of its value is a `proj:valueItem` with a `proj:position` and one of three forms: a `proj:value`, which is a text, a number, or a boolean; a `proj:valueElement`, which is a reference to an element; or a quantity, which has a `proj:numericValue` and a unit. An annotation is a `proj:metadata` of the element it annotates, and its values are held as a feature's values are. A feature nested in a feature of the annotation is reached by `proj:nestedFeature`, one step for each level.

The shape states each fact as a path from the part:

```{literalinclude} example/6-intent/intents/maintenance/shape.ttl
:language: turtle
:caption: intents/maintenance/shape.ttl
```

`weft.toml` offers the intent:

```{literalinclude} example/6-intent/maintenance-table.toml
:language: toml
:caption: weft.toml (append)
```

```console
$ git add weft.toml intents maintenance.sysml
$ weft intent run maintenance --working-tree --focus BAT-1
...
  "passed": true,
  "health": "intact",
  "findings": [],
...
```

`content` holds the facts as Turtle. These are some of them, with the IRIs shortened:

```text
<BAT-1> proj:shortName "BAT-1" ;
    proj:documentation "The cell that powers the display when the mains supply fails. " ;
    proj:valuedFeature <cells> , <mass> , <specificEnergy> , <tools> ;
    proj:metadata <annotation> .

<mass> proj:featureName "mass" ;
    proj:valueItem <item> .

<item> proj:position 1 ;
    proj:numericValue 23 ;
    proj:measurementReference <gram> .

<gram> proj:shortName "g" .

<specificEnergy> proj:featureName "specificEnergy" ;
    proj:valueItem <quantity> .

<quantity> proj:position 1 ;
    proj:numericValue 160 ;
    proj:unitFactor <factor 1> , <factor 2> , <factor 3> .

<factor 3> proj:measurementReference <kilogram> ;
    proj:exponent -1 .

<kilogram> proj:shortName "kg" .

<tools> proj:featureName "tools" ;
    proj:valueItem <item 1> , <item 2> .

<item 2> proj:position 2 ;
    proj:value "gloves" .
```

The documentation text is the one sysml-toolkit gives, which keeps the space before `*/`.

A run on a recorded ref reads the content in the same way.

### Reading a value with a unit

`mass = 23 [g]` states a number and a unit. The number is the literal `proj:numericValue`, and the unit is the element `proj:measurementReference` names. For `[g]` that is the element `SI::gram` of the standard library, which has the same IRI in every project. A query reads the two and the unit's symbol:

```text
?feature proj:featureName ?name ;
    proj:valueItem ?item .
?item proj:numericValue ?number ;
    proj:measurementReference ?unit .
OPTIONAL { ?unit proj:shortName ?symbol }
```

`OPTIONAL` keeps the units with no short name, such as `[one]`. `proj:qualifiedName` gives every unit's full name, such as `SI::gram`.

An item with a unit has no `proj:value`, so an intent that reads only `proj:value` does not hand over the number without its unit. The graph converts nothing: `23 [g]` and `0.023 [kg]` have different numbers and different units. The unit can be a scale, such as `'°C_abs'`, whose zero shift the graph does not state.

`specificEnergy = 160 [W*h/kg]` has a unit that is an expression. The item has no `proj:measurementReference` of its own. It has one `proj:unitFactor` for each unit the expression names, with the unit and its `proj:exponent`: 1 for `W` and `h`, and -1 for `kg`. A query that reads every quantity takes both forms:

```text
?item proj:numericValue ?number .
{
  ?item proj:measurementReference ?unit .
  BIND (1 AS ?exponent)
} UNION {
  ?item proj:unitFactor ?factor .
  ?factor proj:measurementReference ?unit ;
      proj:exponent ?exponent .
}
```

`part-content.rq` reads the two forms with a variable of its own for the unit of a factor. With one variable for both, its `CONSTRUCT` template would state each factor's unit on the item as well. The factors are those the model writes: `[N]` and `[kg*m/s^2]` are two different units in the graph, and `[m*m]` has two factors with the exponent 1.

### Values that are not read

A formula, a quantity whose number is computed, a function call, a feature chain, or a real with more digits than an `xsd:double` holds (`total = a + b`, `load = 2 * 5 [kg]`, `pi = 3.1415926535897932`) has no `proj:valueItem`. The feature has `proj:unreadValue` instead, so `UnreadShape` shows that the model states a value the run did not read. A usage has the values it states, and a value its definition states is on the definition. The graph contract lists [every term and every form of a value](../graph-contract.md#content-graph).

### Closing the content for one intent

The project closes the content for one intent with an entry of its `closed` list:

```{literalinclude} example/6-intent/closed-content.toml
:language: toml
:caption: weft.toml (append)
```

A run of the intent then ends with a denial that names the projection:

```console
$ weft intent run maintenance --working-tree --focus BAT-1
...
  "content": null,
  "denial": {
    "template": "https://example.org/thermostat/holon/model/template/maintenance/working-tree/projection/content",
    "source": "https://example.org/thermostat/holon/working-tree",
    "projection": "content"
  },
...
$ echo $?
1
$ git reset --hard
```

The last command removes the example, which the later pages do not use. The summary cannot be closed, and the text of a requirement or a concern is in it.

## Changing the intent and Weft

Weft reads the intent when the installed graph contract has the major and minor version `contract` states and a patch version that is not earlier. A release of Weft that increments the contract's minor version therefore refuses the intent until the project has read the contract's [list of changes](../graph-contract.md#versioning-of-the-contract), changed what they require, and stated the new version. A project that defines intents pins the Weft release it installs.

A problem with a project's own intents never stops a run of an intent Weft ships, nor `weft check` or `weft validate`. A malformed definition fails its own runs and the `list_intents` tool, and no other intent's run. An `[intent.<name>]` table that names neither an intent Weft ships nor a directory of the project's is refused by the runs of the project's intents, by `list_intents`, and by `weft report` and `weft docs`, and it does not refuse a run of an intent Weft ships while the `intents` key is set. Without the key, every run refuses such a table.
