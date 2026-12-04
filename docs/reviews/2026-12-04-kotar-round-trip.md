# Kotar round trip, 2026-12-04

Spike for [zwelz3/weft#13](https://github.com/zwelz3/weft/issues/13): four graphical edits made in Starforge Kotar's diagram editor, each written back to a git checkout as one commit and measured against the three points of OQ11. The model, the four committed diffs, the element-identity summary, and the browser driver are in `spike/kotar/`.

## Result

Each of the four graphical edits rewrote only the text of the edited element and the references to it. Every resulting state passes `sysmlv2 check --strict`, and every short name, metadata usage, line comment, and block comment of the original model survives all four edits. Kotar does not regenerate the file and does not reformat text outside the edit. Element identity in Kotar is the toolkit's id, as the CLI emits it for the files named without a directory. A rename or a move replaces the ids of the edited element, of the elements it owns, and of the `OwningMembership` through which its package owns it, and leaves every other id unchanged; the declared short name survives both. No request left the machine during the edits.

For OQ11 this measures the STANDARD edition writing a linked local folder, with each commit made by git outside Kotar: on that path a graphical edit reaches git as a targeted change to textual notation and needs nothing beyond tier 0. The adopter's path in OQ11 is Kotar committing to GitLab, which needs the ENTERPRISE edition and was not tested.

## Setup

| Item | Version |
|---|---|
| Kotar | STANDARD 1.2.8-1, image `planetaryutilities/kotar-standard@sha256:9a8c2e7366c861725336067a946d135c70e5538eef08e0d9061e0c7f2ad6b1e2`, served on `127.0.0.1:8080` |
| License | Kotar EULA version 2026.10. The authoring session clicked "I Agree" in the browser profile on the maintainer's instruction of 2026-12-04 |
| Browser | Chrome for Testing 158.0.8127.36, headless, driven by Playwright 1.63.0 on Node 22.23.5 |
| Toolkit | sysml-toolkit 0.13.0 at `c8d256bdf6638d3f867e61850df332da43a0f9e9` (the pin in `toolkit/pins.toml`), CLI built from source without patches |
| Library | SysML-v2-Release at `de1070ae8e79c21532b8004fc663d47b35d0e9fa` |

The model in `spike/kotar/model/` has three files: a stand-in for the Weft profile (`WeftProfile.sysml`), a pump skid (`plant.sysml`), and requirements on it (`requirements.sysml`). It passes `sysmlv2 check --strict` and carries what an edit could disturb: short names on definitions, usages, interface ends, and requirements; the metadata usages `@Component` (with `bearer` values), `@Interface`, `#Process`, `#trace`, `@TraceLinks`, and `@VerificationMethod`; line comments at file start and after statements; block comments as documentation and as notes; tab indentation; runs of blank lines; single-line bodies; and requirements listed out of short-name order. The stand-in's documentation cites `docs/profile.md` and decision 0013, and a comment in `plant.sysml` cites `models/profile-corpus`. None of the three exists on `main`; all three arrive with [zwelz3/weft#61](https://github.com/zwelz3/weft/pull/61). The model is committed as Kotar edited it, so the citations stay.

### Loading the model into Kotar

Kotar's Workspaces panel opens a folder through "Open existing folder…", which calls the browser's `showDirectoryPicker`. A headless browser shows no picker, so the driver replaces `showDirectoryPicker` with a function that returns a directory in the origin-private file system (OPFS), holding a copy of the checkout's `.sysml` files. Both are `FileSystemDirectoryHandle` objects, and Kotar is expected to read and write either through the same interface. A handle from the native picker also carries permission state (`queryPermission` and `requestPermission`) that an OPFS handle does not, and the spike did not exercise it. Kotar opened the directory as a workspace named after it and saved each edit to it as a text file. After each edit the driver copied the directory's files back into the checkout, where git made one commit per edit. A folder on disk chosen in the native picker was not used.

Each edit ran in a new browser session. Before the session the driver replaced the directory's contents with the checkout's `HEAD`, and before the edit it checked that the files Kotar had open were byte-identical to `HEAD`.

### The edits

All four edits were made in the Structure tree view of Kotar's diagram editor, which Kotar labels Beta. No edit used the text editor or the inspector's fields.

1. Add a part: select the part definition `Skid`, choose "New part" in the palette, and type `valve : Valve` into the name field the new node opens.
2. Rename: select the part definition `Pump` and press F2, which opens the node's name for editing, and type `CentrifugalPump`.
3. Move: drag the part definition `BootLoader` from package `Components` onto package `Interfaces`. Kotar asks for confirmation in a dialog naming the element and both packages; the edit confirms with "Move". Dropping the node on the background of the enclosing package `Plant` changes only the layout.
4. Add a satisfy: select the requirement `transferRate`, drag its connection handle onto the part `pump1`, and choose "satisfy". Dragging from `pump1` to `transferRate` offers only "allocate".

### Replay

The four edits were replayed from the original model in a second checkout. The four commits of the replay have the same git tree ids as the four measured commits.

## Results

| Edit | Lines added, removed | Changed outside the edited element | `check --strict` | Short names, metadata, comments |
|---|---|---|---|---|
| 1. Add `part valve : Valve` to `Skid` | 1, 0 | Nothing | Passes | All kept |
| 2. Rename `Pump` to `CentrifugalPump` | 4, 4 in two files | The three references to `Pump`, rewritten token by token | Passes | All kept, including `CMP-001` and `CMP-007` |
| 3. Move `BootLoader` to `Interfaces` | 3, 3 | Nothing | Passes | All kept, including `CMP-005` and `@Component { bearer = firmware; }` |
| 4. Add `satisfy transferRate by pump1` | 1, 0 | Nothing | Passes | All kept |

### Diff size and formatting

The diffs are `spike/kotar/edits/1-add-part.diff` to `4-satisfy.diff`. Kotar writes a new member as one line at the end of its owner's body, indented with tabs like the lines around it:

```diff
 		interface <'IF-005'> supply : FluidLink connect pump.outlet to tank.inlet {
 			@Interface;
 		}
+		part valve : Valve;
 	}
```

The rename changed the declaration and three references in two files, and nothing else on those lines:

```diff
-		part def <'CMP-001'> Pump {
+		part def <'CMP-001'> CentrifugalPump {
...
-		part <'CMP-007'> pump : Pump {
+		part <'CMP-007'> pump : CentrifugalPump {
...
-		subject pump : Pump;
+		subject pump : CentrifugalPump;
...
-	part pump1 : Pump {
+	part pump1 : CentrifugalPump {
```

The move cut the element's three lines verbatim, metadata body included, and appended them to the end of the target package's body. The blank line and the comment that followed the element in `Components` stayed where they were. The satisfy was appended after the existing `satisfy` line, whose trailing comment was kept.

Outside these lines the files are byte-identical to their previous state: tabs, the runs of blank lines, single-line bodies, the out-of-order requirements, and every comment. Kotar wrote no file to the folder other than the edited `.sysml` files, so the diagram layout is not part of the commit.

### Grammar

The original and all four edited states pass `sysmlv2 check --strict` at the pinned toolkit commit with no finding. Kotar reported no finding on any state either. None of the edits produced a construct outside the grammar the toolkit checks.

### Element identity

Kotar's user interface names an element by its qualified name and source range and shows no element id. Kotar also runs a SysML v2 API service inside the browser tab and records autosave commits to it while a workspace is open. Its `GET /svc/sysmlv2/projects/{project}/commits/{commit}/elements` endpoint returns element ids, and `spike/kotar/identity.json` compares them across the autosave commits of the replay.

All 449 ids of the final state are among the ids the pinned toolkit CLI emits for the same three files with `sysmlv2 convert --to full-json --lib <library> WeftProfile.sysml plant.sysml requirements.sysml`, run in the state's directory, so identity in Kotar is the toolkit's identity. The order of the files does not change the ids, but their paths do: given as absolute paths, or as paths under a subdirectory, the same files produce ids that share none with Kotar's, because the source name is part of an element's identity (M2 in `spike/RESULTS.md`). The two sessions that produced the same model state produced the same ids.

| Edit | Elements before, after | Ids kept | Ids replaced |
|---|---|---|---|
| 1. Add a part | 436, 441 | 436 | None; 5 added under `Skid::valve` |
| 2. Rename | 441, 441 | 421 | 20: `Pump`, its features and metadata usage, their relationships, and its owning membership |
| 3. Move | 441, 441 | 431 | 10: `BootLoader`, its metadata usage, their relationships, and its owning membership |
| 4. Add a satisfy | 441, 449 | 441 | None; 8 added for the satisfy |

A rename and a move therefore replace the id of the edited element, of everything it owns, and of the `OwningMembership` through which its package owns it, and keep every other id, including the elements that reference the renamed definition. This is the behavior spike 1 measured for the toolkit's ids (M1), and it supports OQ2's choice of declared short names as identity: `CMP-001` and `CMP-005` survive the edits that replace the ids.

### Git

Opened on a folder with no `.git` directory, Kotar's Source Control view states that the folder has no git repository and that Kotar never initializes one. Its autosave history goes to the in-tab SysML v2 API.

A separate session opened a copy of the checkout with its `.git` directory, made the first edit, and left the workspace open for 60 seconds. Kotar showed the checked-out branch and one changed file. It created no commit, branch, or object; the only change under `.git` was the stat data in `.git/index`, whose entries were unchanged. The option to commit valid model states automatically, which Kotar's manual describes, was left at its default and not tested.

### Network

The driver logged every request the browser context made, and the Chromium net log was recorded for the four replay sessions. During the edits every request went to `127.0.0.1:8080`, the Kotar container, including the in-tab API's requests under `/svc/`. The net logs show no socket to any other address and no host resolution other than `127.0.0.1`.

One request in total left the machine across all sessions: `GET https://registry.npmjs.org/types-registry`, made by Kotar's TypeScript language service while Kotar's bundled example workspace was open, before the model's folder was opened. It failed because the headless browser did not trust the environment's proxy certificate. No sign-in, AI assistant, push, or mirror feature was used.

## Not tested

- The ENTERPRISE edition and committing from Kotar to GitLab. Weft has no ENTERPRISE license.
- A folder on disk chosen through the native directory picker. The OPFS directory stands in for it.
- Kotar's automatic commits, its text editor, its formatter, the inspector's editable fields, and diagram edits that author short names or metadata.
- Larger models, edits that cross files, and edits to models whose text does not parse.

## Reproducing

The driver in `spike/kotar/driver/` uses Playwright 1.63.0 (`npm install playwright@1.63.0`) and its Chromium, and has no `package.json`. The EULA is accepted in the browser profile before the driver runs; the driver does not accept it. With the container running on port 8080 and `KOTAR_WORK` naming a writable directory that holds the browser profile, logs, and screenshots:

```
docker run -d --rm --name kotar -p 127.0.0.1:8080:8080 planetaryutilities/kotar-standard@sha256:9a8c2e7366c861725336067a946d135c70e5538eef08e0d9061e0c7f2ad6b1e2
export KOTAR_WORK=<work dir> KOTAR_REPO=<git checkout holding spike/kotar/model's files>
node spike/kotar/driver/open-folder.js
for edit in add-part rename move satisfy; do
  node spike/kotar/driver/edit.js $edit && git -C "$KOTAR_REPO" commit -qam "$edit"
done
node spike/kotar/driver/identity.js
python spike/kotar/identity.py "$KOTAR_WORK/kotar-logs" > spike/kotar/identity.json
```

`identity.js` writes the API's element dumps to `$KOTAR_WORK/kotar-logs`. `identity.py` labels each element by its type and the names along its owner chain and compares consecutive states across the last five autosave commits, which are the replay's original state and its four edits. It also checks the final state's ids against the output of the CLI invocation in the section on element identity, and needs `SYSMLV2_BIN` and `WEFT_SYSML_LIBRARY` for that. Run on the dumps of this spike it reproduces the committed `identity.json` byte for byte.

`KOTAR_NETLOG=<file>` records a Chromium net log for a session. `gitprobe.js <checkout> <out dir> <milliseconds>` runs the git session. `python -m pytest -o addopts="" spike/kotar/test_kotar.py` applies the committed diffs to `spike/kotar/model/` and checks the line counts, the tab indentation of added lines, the survival of short names, metadata, and comments, and the id summary; with `SYSMLV2_BIN` and `WEFT_SYSML_LIBRARY` set it also runs the strict check on each state.

This record quotes the model text, which the EULA (section 5) leaves with its author, and outputs observed while using Kotar. It contains no screenshots of Kotar's interface.
