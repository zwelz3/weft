# Status

State of the project as of 2026-12-02. The session that changes the project's state updates this file before it ends; [AGENTS.md](AGENTS.md) holds the rules that do not change from session to session.

## Phase

Design, with a package skeleton and spike evidence. The repository holds decision records 0001 to 0011, open questions OQ1 to OQ17, plans for the profile, the adopter's capabilities, the 1.0 release, example intents, a tier 1 enforcement spike, and an MCP service, a proposed OpenMBEE Workshop 2027 submission, five thread queries, a draft graph contract, the results of spikes 1 and 2 under `spike/`, public stand-in data under `data/fprime-comccsds/`, and a `weft` package with no functionality beyond its version. CI builds the sysml-toolkit wheel at the pinned commit with Weft's patch series applied (none yet) and runs the tests on Linux and Windows for Python 3.11 to 3.13.

## Blockers

Issues labeled `blocker` stop the next step of work; `blocked` marks work waiting on them or on something outside the project; `release-1.0` marks what has to be settled before 1.0.

| Issue | Blocks |
|---|---|
| [zwelz3/weft#15](https://github.com/zwelz3/weft/issues/15) Choose the domain for Weft's own vocabulary | The profile package and alignment file ([zwelz3/weft#21](https://github.com/zwelz3/weft/issues/21)), the projection namespace ([zwelz3/weft#18](https://github.com/zwelz3/weft/issues/18)), and 1.0 |
| [zwelz3/weft#17](https://github.com/zwelz3/weft/issues/17) Which requirement link types the adopter treats as distinct | The profile's trace metadata ([zwelz3/weft#21](https://github.com/zwelz3/weft/issues/21)) |
| [zwelz3/weft#16](https://github.com/zwelz3/weft/issues/16) The long-term architecture between Flexo and Kotar (OQ14) | Filing both upstream reports and any tier 1 work; not the profile, derivation, or reports |
| [zwelz3/weft#13](https://github.com/zwelz3/weft/issues/13) Kotar round trip (blocked on the Kotar container release) | Confirming that graphical editing in Kotar works at tier 0 (OQ11) |

## Settled

| Decision | Content |
|---|---|
| [0001](docs/decisions/0001-git-is-the-record.md) | SysML v2 textual notation in git is the record. Flexo MMS is an optional one-way mirror (tier 1), and every core feature works at tier 0 without a server. |
| [0002](docs/decisions/0002-sysml-toolkit-for-parsing-and-checking.md) | sysml-toolkit parses, checks, and converts to and from SysML v2 API JSON. |
| [0003](docs/decisions/0003-holonic-for-graph-organization.md) | holonic organizes the derived graphs, one holon per model version. |
| [0004](docs/decisions/0004-python.md) | Python, 3.11 or later. |
| [0005](docs/decisions/0005-component-stereotype.md) | Component is a role. A required, open `bearer` list records whether a material artifact bears it, the material entity carrying an information content entity's concretization does, or a project-declared kind does. Accepted 2026-10-08. |
| [0006](docs/decisions/0006-interface-stereotype.md) | Interface applies to definitions and usages. Without `individual` they are specifications (prescriptive information content entity). With `individual` they are realized connections (material entity) linked to the specification they specialize, with no subclass axiom across the two. Accepted 2026-10-08, revised 2026-11-26. |
| [0007](docs/decisions/0007-action-definition-stereotype.md) | The `action def` stereotype is named Process and aligns to BFO process, because CCO's Function is a disposition. Accepted 2026-10-08. |
| [0008](docs/decisions/0008-requirement-stereotype.md) | Requirement needs no metadata tag: the metaclass classifies, and the declared short name identifies a requirement the thread links to. Requirement statements align to CCO prescriptive information content entity, not to the requirement checks SysML defines as instances. Accepted 2026-11-26; a user story is a requirement or concern with a stakeholder. |
| [0009](docs/decisions/0009-iri-bases.md) | Standard-library elements keep OMG's identifiers; each project and library package mints under its own configured base. Accepted 2026-11-26. |
| [0010](docs/decisions/0010-model-holon.md) | One model holon per Weft project configuration describes the model, reaches each recorded ref's version holon (minted per ref) and each source holon through icon portals, and offers intents, SHACL shapes of what a process needs, run in ephemeral working holons. Intents guide at tier 0. Accepted 2026-11-30. |
| [0011](docs/decisions/0011-toolkit-patches.md) | Changes to sysml-toolkit are carried in `toolkit/patches/` as a `git format-patch` series against the pinned commit, applied in CI before the bindings are built, each written as an upstream contribution. Accepted 2026-12-02. |

## Open work

| Item | Location | State | Next action |
|---|---|---|---|
| Graph contract for holons | [docs/graph-contract.md](docs/graph-contract.md), [decision 0010](docs/decisions/0010-model-holon.md) | Decision 0010 accepted 2026-11-30; the IRI patterns for the model holon, version holons (per ref, with ref names escaped), the model holon's portals, capabilities, and intent shape graphs are not yet stated | State the patterns; the Weft terms for the current ref, a portal's ref name, and a ref's resolved commit wait on [zwelz3/weft#15](https://github.com/zwelz3/weft/issues/15) |
| Intents | [OQ17](docs/OPEN-QUESTIONS.md), [docs/plans/intent-examples.md](docs/plans/intent-examples.md) | Planned: five candidate intents for model-based systems engineering; the first two are verification status and the verification task, both for SVC-COMQUEUE-013 on the F Prime stand-in | Waits on the SysML model of the stand-in from [zwelz3/weft#22](https://github.com/zwelz3/weft/issues/22) |
| MCP service | [docs/plans/mcp-service.md](docs/plans/mcp-service.md) | Planned: one local MCP service for capture (check, lint, policy validation, describe, transform) and serving (run an intent, with its validation report and provenance) | A decision record for the tool contract, transport, write scope, and packaging; the capture tools wait only on the stand-in model from [zwelz3/weft#22](https://github.com/zwelz3/weft/issues/22) |
| OpenMBEE Workshop 2027 submission | [docs/outreach/openmbee-2027-proposal.md](docs/outreach/openmbee-2027-proposal.md) | Proposed: a talk and demonstration replaying F Prime pull request 6174 on the stand-in, with a measurement against F Prime's Markdown design document; not submitted | The maintainer registers the abstract by 2026-12-15; the demonstration's thread chain waits on [zwelz3/weft#22](https://github.com/zwelz3/weft/issues/22) |
| Enforcing intents at tier 1 | [docs/plans/intent-enforcement-spike.md](docs/plans/intent-enforcement-spike.md) | Research spike planned | Starts once the first example intent runs at tier 0 and [zwelz3/weft#16](https://github.com/zwelz3/weft/issues/16) is settled |
| Adopter capabilities | [docs/plans/adopter-capabilities.md](docs/plans/adopter-capabilities.md) | Drafted; four of five questions answered | User stories are requirements or concerns with a stakeholder (decision 0008). Link types: [zwelz3/weft#17](https://github.com/zwelz3/weft/issues/17). Kotar check: [zwelz3/weft#13](https://github.com/zwelz3/weft/issues/13) |
| Data for the spike | [zwelz3/weft#1](https://github.com/zwelz3/weft/issues/1) | Public stand-in merged in [zwelz3/weft#10](https://github.com/zwelz3/weft/pull/10) under `data/fprime-comccsds/`; the issue stays open for the adopter's own component | Use the stand-in in [zwelz3/weft#22](https://github.com/zwelz3/weft/issues/22) |
| Spikes 1 and 2 | [spike/RESULTS.md](spike/RESULTS.md) | Done; merged in [zwelz3/weft#8](https://github.com/zwelz3/weft/pull/8) and [zwelz3/weft#9](https://github.com/zwelz3/weft/pull/9), and [zwelz3/weft#2](https://github.com/zwelz3/weft/issues/2) closed | Steps 6 and 7 on the F Prime data: [zwelz3/weft#22](https://github.com/zwelz3/weft/issues/22) |
| Release 1.0 gates | [docs/plans/release-1.0.md](docs/plans/release-1.0.md) | Listed | [zwelz3/weft#15](https://github.com/zwelz3/weft/issues/15) (vocabulary domain), [zwelz3/weft#18](https://github.com/zwelz3/weft/issues/18) (OQ15), [zwelz3/weft#19](https://github.com/zwelz3/weft/issues/19) (OQ16), and [zwelz3/weft#20](https://github.com/zwelz3/weft/issues/20) (ontologist review) |
| Stable identity on SysML v2 | [zwelz3/weft#12](https://github.com/zwelz3/weft/issues/12) | Tracked | Requirements keyed by short name, claims by their ends, and the toolkit's sidecar from the identity patch series for other linked elements |
| Profile | [docs/plans/profile-brief.md](docs/plans/profile-brief.md) | Stereotypes decided in 0005 to 0008 | Write the profile package and alignment file: [zwelz3/weft#21](https://github.com/zwelz3/weft/issues/21), blocked by [zwelz3/weft#15](https://github.com/zwelz3/weft/issues/15) and, for trace metadata, [zwelz3/weft#17](https://github.com/zwelz3/weft/issues/17) |
| Identity patch series for sysml-toolkit | [decision 0011](docs/decisions/0011-toolkit-patches.md), [docs/plans/toolkit-identity-patch.md](docs/plans/toolkit-identity-patch.md) | Designed against 0.13.0; no patch written. Replaces the unfiled report in [docs/outreach/sysml-toolkit-rename-stable-identity.md](docs/outreach/sysml-toolkit-rename-stable-identity.md) | Patch 1 (identity through the toolkit's own edits) with the M1 re-measurement. Post the design upstream before submitting a patch |
| Report to Flexo maintainers | [docs/outreach/flexo-sysmlv2-rdf.md](docs/outreach/flexo-sysmlv2-rdf.md) | Drafted and reviewed, to be filed | Blocked by [zwelz3/weft#16](https://github.com/zwelz3/weft/issues/16) (OQ14) |
| holonic enhancements | [#51](https://github.com/zwelz3/holonic/issues/51), [#52](https://github.com/zwelz3/holonic/issues/52), [#53](https://github.com/zwelz3/holonic/issues/53), [#57](https://github.com/zwelz3/holonic/issues/57), [#58](https://github.com/zwelz3/holonic/issues/58), [#59](https://github.com/zwelz3/holonic/issues/59), [#60](https://github.com/zwelz3/holonic/issues/60) | #30 and #50 merged to holonic `main` in [zwelz3/holonic#54](https://github.com/zwelz3/holonic/pull/54), with two defects found during that work fixed in [zwelz3/holonic#56](https://github.com/zwelz3/holonic/pull/56); not yet released | Until holonic 0.9.0 is released, Weft pins holonic `main` at `067f5ea` (decision 0003), the merge of #56, which follows #54. #52 after spike step 7, which supplies its two-version fixture. #51 and #53 deferred: the adopter needs no cross-source identity yet, and Kotar works against git rather than Flexo. #57 to #60, filed for decision 0010, are open; until #58 and #60 are fixed, Weft checks portal types itself and registers each run's portals on the source holons. |

The design questions behind this work are in [docs/OPEN-QUESTIONS.md](docs/OPEN-QUESTIONS.md) (OQ1 to OQ17).

## Versions reviewed

| Project | Version | How it was reviewed |
|---|---|---|
| [sysml-toolkit](https://github.com/Open-MBEE/sysml-toolkit) | 0.13.0, pinned at `c8d256bdf6638d3f867e61850df332da43a0f9e9` with SysML-v2-Release at `de1070ae8e79c21532b8004fc663d47b35d0e9fa` (decision 0002) | First from a source archive of `main` with no commit hash recorded, then from a clone at `821221767c3c56cb1ebe7da22666197a47c9c645`, built with Rust 1.97 and run against SysML-v2-Release `de1070ae8e79c21532b8004fc663d47b35d0e9fa` (fetched with `git submodule update --init spec-refs/SysML-v2-Release`). The probe's results are in [docs/plans/adopter-capabilities.md](docs/plans/adopter-capabilities.md). Release 0.13.0 was built from a clone at `c8d256bdf6638d3f867e61850df332da43a0f9e9` with Rust 1.98.1 on 2026-12-02; its bindings accept `graph_format`, and spike 1's measurements were not re-run on it. |
| [flexo-mms-sysmlv2](https://github.com/Open-MBEE/flexo-mms-sysmlv2) | Commit `61d1c9da77e1f0eebd4734290b8bb04fb04162f0` | Clone |
| [holonic](https://github.com/zwelz3/holonic) | `main`, reviewed at `d8d1758752827c35fc6781e89e01557b6e5e1825` after the 0.8.0 release; pinned at `067f5ea2bdeeb2f7415593def90188b213d029f3`, the merge of #56 (decision 0003) | Clone and source archive |
| [OpenSysML](https://github.com/Open-MBEE/OpenSysML) | Documentation only; `main` was at `a5bd7eb7d8462ff1308cfab7b1046f58245e3d53` on 2026-10-08 | README on pkg.go.dev, which is not tied to a commit; opensysml.org was unreachable from the session that reviewed it |

## Findings that are easy to rediscover

- The toolkit's Python package is named `sysmlv2`, and that name on PyPI belongs to an unrelated placeholder project. The bindings are built from source (decision 0002).
- Flexo's per-ref SPARQL endpoints choose the dataset only for queries that name no graphs, and holonic's layer reads use `GRAPH` patterns ([zwelz3/holonic#53](https://github.com/zwelz3/holonic/issues/53)).
- holonic validates the union of a holon's interior graphs, so two model versions cannot share a holon (OQ3).
- Claude Code reads `AGENTS.md` when no `CLAUDE.md` exists in the working directory or above it (v2.1.277 or later). Adding a `CLAUDE.md` to this repository stops that unless the new file imports `@AGENTS.md`.

## Working conventions

The maintainer pushes directly to `main` while the project is in design; contributions arrive as pull requests on this repository, stacked when one depends on another. Commits are authored by the maintainer, and agents add no AI attribution to commits or to pull request bodies (AGENTS.md rule 11). Documents are drafted with the `better-language-skill` skill.
