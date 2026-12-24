# 0026. An issue snapshot states each issue's status and the keys it covers

- Status: proposed 2026-12-24, with every numbered choice under Decisions for the maintainer at its default (for [zwelz3/weft#226](https://github.com/zwelz3/weft/issues/226))
- Date: 2026-12-24
- Precedent: the maintainer's ruling of 2026-12-24 on #226, that both parts are built, in place of the deferral of 2026-12-21 on [zwelz3/weft#224](https://github.com/zwelz3/weft/issues/224)
- Extends: [0013](0013-trace-metadata.md), by what a snapshot of a key kind's issues states; its decision text does not change

## Context

An issue snapshot gives each issue a `state` of `open` or `closed`, which the gap analysis reads, and a `state_reason`. An issue system can have a workflow status beside the two states, such as `In Review`, and an adopter stored that name in `state_reason` for lack of a column, which displaces the reason.

A model's `trackedBy` keys can name issues that a snapshot was never meant to hold, such as an issue of another project of the same issue system. The report gave such a key the state of a key that the snapshot should hold and does not, `not synchronized`, and listed both under `unsynchronized-issue`. A reader could not tell a stale or mistyped key from one outside the synchronization.

## Decision

A snapshot has two optional parts. A snapshot without them is read and reported as before.

The column `status` holds the issue system's own status name. A cell that is not empty is emitted as `iss:status`, a string. The report shows it after the state and the state reason.

The third heading line `# synchronized-scope:` holds one or more key prefixes separated by `;`. Each is emitted as `mdl:synchronizedScope`, a string, in the context of the snapshot's source holon, because it describes the snapshot and no issue. A free-text scope could be shown and could not decide whether a key is covered.

The report compares a prefix with the identifier of a key of the snapshot's issue system. A key the snapshot does not hold is `not synchronized` when a prefix covers it, and `outside the snapshot's scope` when none does. The gap analysis lists the first under `unsynchronized-issue` and the second under a kind of its own, `out-of-scope-issue`.

## Decisions for the maintainer

1. The place of the status in the matrix. Default: after the state and its reason, `open, In Review` and `closed: completed, Done`; the JSON holds it under `status` when the snapshot gives one. Alternative: the status in place of the reason, which hides a value the snapshot gives.
2. The status in a comparison. Default: `weft report --compare` compares the state and the state reason and not the status, so a comparison does not list an issue that moved from one open status to another. Alternative: compare it, which lists every requirement whose issue moved.
3. The separator of the prefixes. Default: `;`, as in the `labels` column and the test inventory. Alternative: a line per prefix, or a space, which a key can hold.
4. What a prefix is compared with. Default: the text of the key after its kind, with its letter case, because two keys that differ in case are two issues. Alternative: the key with its kind (`ticket:PROJ-`), which repeats what the source table states.
5. A key outside the scope. Default: a gap kind of its own, listed only when a paired snapshot states a scope, so a mistyped prefix in the model stays visible. Alternatives: the matrix alone, or nothing.
6. A row whose key is outside the scope its snapshot states. Default: refused, because the file contradicts itself; the refusal also finds a prefix written with its kind, in another letter case, or with another separator. Alternative: accept the row and show its state.
7. Two snapshots of one issue system paired with one ref. Default: refused as before, whatever their scopes, because a report shows one state of an issue; one snapshot names several prefixes. A scope says nothing of a key of another issue system, whose snapshot has a scope of its own or none. Alternative: accept two whose scopes cannot cover one key.
8. `weft sync issues`. Default: it writes neither part. GitHub gives an issue no status beside its state and state reason, and the status fields of its projects are not read. The command reads every issue of the repository the second line names, so every key under that base is covered. Alternative: none that GitHub's issue data supports.
9. The form that carries the scope. Default: a heading line, which Weft 0.0.5 and earlier refuse. Those versions ignore only a column they do not know. They refuse any text added to the two existing heading lines and any unknown key of a `[source.<name>]` table. Alternative: a column `scope` that each row repeats, which they would ignore; a snapshot with no row could not state its scope, and two rows could state different ones.

## Consequences

- Weft 0.0.5 and earlier ignore the `status` column. A snapshot with the scope line is refused by them, with an error that names the table's columns and not the line. From this change, an error quotes a heading line the adapter does not read.
- The graph contract gains two terms, an additive increment (decision 0020).
- When the scope is the only difference between two refs, `weft report --compare` lists each requirement that names a key whose coverage changed. For a scope added at the second ref, it lists each key the scope leaves outside as a change of the Issues column from `not synchronized` to `outside the snapshot's scope`, as a new entry of `out-of-scope-issue`, and as a closed entry of `unsynchronized-issue`. A project sees these entries once, when it adds the line. The lines on synchronization of the comparison state each ref's scope.
- The wording of R8.2 states that the keys outside a stated scope are listed apart.
- A scope that no prefix describes, such as the result of a query, is not stated, and the snapshot then has no scope line.
