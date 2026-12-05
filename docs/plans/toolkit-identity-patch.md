# Element identity that follows the source text: a patch series for sysml-toolkit

Decision 0011 carries Weft's changes to sysml-toolkit as a patch series for upstream. This brief states the identity changes in that series, which give text-authored elements identifiers that survive renames, moves, and insertions. It is written against release 0.13.0 (commit `c8d256bdf6638d3f867e61850df332da43a0f9e9`), whose `IDS.md` and `crates/sysmlv2-transform/src/lib.rs` are the sources for every statement here about the toolkit.

## What the toolkit does at 0.13.0

Every user element's id is derived from its owner's id and a segment (its name, or its position when it has no name or its name is taken), and a document's root is derived from its source name. The derived id is what CBOR id elision and compact deltas rely on, so `IDS.md` defers rename stability until a design preserves deterministic reconstruction, compact internal deltas, and compatibility with payloads that carry explicit ids.

With `toolkit/patches/0002-fix-syntax-keep-dependency-body-annotations.patch` applied, the annotating elements in a dependency's body have positional ids as well: in `dependency d from a to b { /* c */ @M; }` the comment takes the id that `@M;` has when it is alone in the body, which is M1's behavior (OQ2), and the identity changes cover these elements as they cover every other positional element.

A session loaded from interchange JSON already keeps ids that differ from the derivation. `Session` holds `explicit_ids`, a map from derived id to the id the document carried and the element's metaclass, and re-applies it after every rebuild. The map is keyed by the derived id, so an edit that changes an element's derived id (a rename, a move, or an insertion before a positional element) retires the element's entry, and the element takes its new derived id. A session opened from text has no entries.

The transformation API (`rename`, `move_member`, `insert_member`, `remove`, `extract_definition`) edits text by splices. While committing, it already computes how each reference site's span shifts across the splices (`rebound_sites`), so the correspondence between an element's text before and after the edit is available in the commit path.

## Design

The element's identifier and its derivation key are separated, as the first candidate in `IDS.md`'s backlog entry proposes. The derived id stays the derivation key and is unchanged by this series. The identifier is the id `explicit_ids` overlays, and it follows the element's source text rather than its derived key. Where the two are equal, which is every element that has not been edited in a way that moves its derived id, nothing is recorded and nothing changes on the wire.

Three identity changes implement it, each usable without the next. A fourth, described under the next heading, keeps the compact encoding. Each change is one or more files in `toolkit/patches/`, whose numbers order the whole series; the numbers here name the changes and not those files.

| Identity change | Change | Public surface |
|---|---|---|
| 1 | A session can be opened with stable identity, which seeds every user element's identifier with its derived id. On commit, the session pairs each element before the edit with its element after the edit by the start of its declaration, shifted across the splices, and with its metaclass; `move_member` supplies the pairing for the text it relocates. The identifier moves to the paired element's new derived key. An element with no pair (a removed element) loses its identifier, and an element with no predecessor (an inserted element) takes its derived id | A Rust constructor option and a Python keyword on `from_files` and `from_sources` |
| 2 | A sidecar persists the identifiers that differ from the derivation, so they survive the session. It records, per source name, each divergent element's derived key, identifier, and metaclass. Loading text with a sidecar fills `explicit_ids` from it, through the existing metaclass guard; a commit in a stable session returns the updated sidecar | A sidecar reader and writer in Rust and Python, and a CLI option on the verbs that emit ids |
| 3 | Rebasing across an edit made outside the toolkit. Given the sources and sidecar of a previous state and the current sources, the session diffs each unit's text with the same source name, derives the span correspondence from the diff, and pairs elements as in identity change 1 | `Session::rebase_identity` in Rust and Python, and a CLI verb |

Identity change 3 is what Weft's workflow needs, because most edits reach git from an editor or an agent rather than through the transformation API. Identity changes 1 and 2 are its parts, and they are separable contributions.

A new element whose derived id equals an identifier another element still holds would take that identifier and break uniqueness. Identity change 3 gives it `uuid5(derived id, "rebased")` instead, repeated until the result is free, which is deterministic for the same sources and sidecar.

## What the design preserves

The derivation is unchanged, so `derive_ids` and every golden fixture under the toolkit's id tests hold without regeneration. Divergent identifiers are emitted through the overlay a session loaded from JSON already uses, so payloads with explicit ids load as they do today. A session opened without stable identity and without a sidecar behaves exactly as at 0.13.0.

Compact deltas are not preserved by identity changes 1 to 3 alone. At 0.13.0 a session that holds any explicit id refuses id-elided snapshots and elided deltas (`CBOR.md`, flag `explicitIds`), because an elided payload would lose the ids. Under the series, a single rename would therefore cost a stable session its elided encoding for the whole model. A fourth identity change adds an identifier exception section to the elided form (derived key to identifier, for divergent elements only), on the pattern of the owner-exception section `CBOR.md` already defines for backpointers, so elision applies to every element that has not diverged. That change alters the wire format, which `IDS.md` holds back until the design is accepted, so it is proposed with the design rather than submitted with identity changes 1 to 3.

## Limits

- An element cut and pasted to another place in an editor appears in the text diff as a deletion and an insertion, so identity change 3 gives it a new identifier. `move_member` keeps it.
- A source file renamed between two states changes its document root and has no unit to diff against. Identity change 3 accepts an explicit mapping from old to new source names; without one, the unit's elements take new identifiers.
- An element whose declaration is rewritten in place (its keyword or its whole header replaced) may have no declaration start in common with its predecessor, and is treated as removed and inserted.

## Acceptance criteria

1. The toolkit's existing test suite and its id corpus gate (`tests/ids_derive.rs`) pass unchanged with the series applied.
2. On spike 1's M1 variants, re-measured with the patched toolkit and stable identity, no untouched element changes or is reassigned its identifier, and every edited element keeps its identifier except those the edit removes. The variants are `rename`, `insert`, `insert-above-anonymous`, `move`, `move-within-package`, `reorder`, and `extract`.
3. The same holds when each variant's text is produced by an editor and the identifiers are recovered with identity change 3 from the baseline and its sidecar, except for the cases under Limits.
4. A session opened without stable identity emits byte-identical compact JSON and CBOR to 0.13.0 on the toolkit's golden fixtures.
5. A sidecar round-trips: loading text with the sidecar a commit wrote reproduces the identifiers of that commit's session.
6. With identity change 4, a stable session whose sidecar has divergent entries produces an elided snapshot and elided deltas that decode to the same identifiers, and its elided snapshot grows by the exception section only.

## What changes in Weft

OQ2's sidecar map becomes the toolkit's sidecar, so Weft keeps no identity format of its own. Weft passes the toolkit project-relative source names, which `IDS.md` at 0.13.0 recommends and which spike 1's M2 showed is part of every element's identity. A CI check in a Weft project rebases the sidecar from the parent commit and fails when the committed sidecar differs, so the sidecar in git is always the one the text implies.

Element IRIs that Weft mints from toolkit ids change for any element whose identifier now differs from its derived id, so adopting the series is a graph-contract change (AGENTS.md rule 3). CI builds `toolkit/patches/` into Weft when a pull request merges, so the pull request that adds an identity change to the series records it in `docs/graph-contract.md` (decision 0011). Requirements keep their IRIs from declared short names (decision 0008), and `satisfy` claims keep theirs from their two ends (OQ2), so the change reaches only the elements the thread links to by toolkit id.

## Order of work

1. Move the pin in decision 0002 to 0.13.0, so the series is written against the current release.
2. Identity change 1, with the M1 measurement of criterion 2 restricted to toolkit edits.
3. Identity change 2.
4. Identity change 3, and criterion 3.
5. Identity change 4 and criterion 6, after the toolkit's maintainers have accepted the design.
6. Weft's use of the series (source names, the sidecar check) once identity change 3 exists.

The series is not submitted upstream until the maintainer decides to (2026-12-02, AGENTS.md rule 20). When it is, the design goes to the toolkit's issue tracker before the first identity change, because `IDS.md` asks for the identity-lifecycle design to be compared with the alternatives it lists, and a patch submitted without that comparison would ask the maintainers to accept the design and the code at once.
