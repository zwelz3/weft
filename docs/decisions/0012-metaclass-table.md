# 0012. The package ships a metaclass table generated from OMG's SysML JSON schema

- Status: accepted
- Date: 2026-12-03, accepted 2026-12-04

## Context

The derivation of the normative graph types each element by its metaclass's IRI and decides each property's range before emitting it (AGENTS.md rule 5, R2.1, R2.2). Both facts come from OMG's `SysML.schema.json` at revision 20250201, which sysml-toolkit pins by SHA-256 in `tools/fetch-spec-refs.pins` and downloads rather than carrying. The toolkit's `spec-refs/README.md` states that the schema is published under OMG's specification terms, which do not allow reposting it.

The derivation needs, for each metaclass, its `$id`, which properties hold references, and, for an error message, the metaclass each reference property ranges over. It needs none of the schema's descriptions, required lists, or literal property types. `src/weft/data/sysml-metaclasses.json` holds exactly those facts for 175 metaclasses and 10,032 (metaclass, property) pairs, with the toolkit commit and the schema's SHA-256. `scripts/schema_table.py` generates it from the schema in a toolkit checkout. The wheel ships it, so AGENTS.md rule 13 requires a compatibility assessment before packaging.

The toolkit takes the same approach for its own use. Its Apache-2.0 repository checks in `crates/sysmlv2-model/src/schema_props.rs`, generated from the same schema, which lists every property of each concrete metaclass with a shape code, and the bindings Weft builds compile that table in. The toolkit's catalog does not separate reference-valued properties from literal arrays, and the bindings expose no call that lists a metaclass's properties or says which of them hold references.

## Decision

The package ships the generated table. It holds identifiers and structural facts the schema states (metaclass names, their `$id` IRIs, property names, and range metaclass names) and no text copied from the schema. The table is regenerated, never edited, and `src/weft/test/test_metamodel.py` compares it with the schema and its digest with the toolkit's pin wherever a checkout holds them.

This record states Weft's assessment that a table of names and structural facts is not a reposting of the schema. The maintainer accepted the assessment on 2026-12-04; it is not legal advice.

## Consequences

Every Weft installation carries the table, so a derivation needs no network access and no schema file (AGENTS.md rule 9).

The table changes with the pinned schema revision. A revision that adds or renames a metaclass changes emitted class IRIs, which is a graph-contract change under AGENTS.md rule 3.

No CI job holds the schema, so CI does not compare the table with it. The comparison runs where a contributor's toolkit checkout holds the schema.

If OMG's terms are read to cover such a table, the alternative below replaces it, and the derivation's interface does not change.

## Alternatives considered

A patch in `toolkit/patches/` (decision 0011, AGENTS.md rule 20) that exposes each metaclass's reference-valued properties and their ranges through the bindings would let Weft ship nothing derived from the schema. The toolkit's existing catalog lacks the reference distinction, so the patch extends the toolkit's generator as well as the bindings. It was not chosen because the table already works and the patch would be an upstream contribution with its own review, and it remains the route if the assessment above is not accepted.

Reading the schema at run time from a toolkit checkout was rejected because it makes every derivation depend on a file OMG serves and the package cannot carry, which contradicts AGENTS.md rule 9 for any user without a toolkit checkout.
