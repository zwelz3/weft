# Decision records

Each record states one decision, its context, and its consequences. The table summarizes the accepted records.

| Decision | Content |
|---|---|
| [0001](0001-git-is-the-record.md) | SysML v2 textual notation in git is the record. Flexo MMS is an optional one-way mirror (tier 1), and every core feature works at tier 0 without a server. |
| [0002](0002-sysml-toolkit-for-parsing-and-checking.md) | sysml-toolkit parses, checks, and converts to and from SysML v2 API JSON. |
| [0003](0003-holonic-for-graph-organization.md) | holonic organizes the derived graphs, one holon per model version. |
| [0004](0004-python.md) | Python, 3.11 or later. |
| [0005](0005-component-stereotype.md) | Component is a role. A required, open `bearer` list records whether a material artifact bears it, the material entity carrying an information content entity's concretization does, or a project-declared kind does. Accepted 2026-10-08. |
| [0006](0006-interface-stereotype.md) | Interface applies to definitions and usages. Without `individual` they are specifications (prescriptive information content entity). With `individual` they are realized connections (material entity) linked to the specification they specialize, with no subclass axiom across the two. Accepted 2026-10-08, revised 2026-11-26. |
| [0007](0007-action-definition-stereotype.md) | The `action def` stereotype is named Process and aligns to BFO process, because CCO's Function is a disposition. Accepted 2026-10-08. |
| [0008](0008-requirement-stereotype.md) | Requirement needs no metadata tag: the metaclass classifies, and the declared short name identifies a requirement the thread links to. Requirement statements align to CCO prescriptive information content entity, not to the requirement checks SysML defines as instances. Accepted 2026-11-26; a user story is a requirement or concern with a stakeholder. |
| [0009](0009-iri-bases.md) | Standard-library elements keep OMG's identifiers; each project and library package mints under its own configured base. Accepted 2026-11-26. |
| [0010](0010-model-holon.md) | One model holon per Weft project configuration describes the model, reaches each recorded ref's version holon (minted per ref) and each source holon through icon portals, and offers intents, SHACL shapes of what a process needs, run in ephemeral working holons that portal templates in the model holon's boundary fill. Intents guide at tier 0, and a closed input's template is suspended with `cga:isTraversable false`. Accepted 2026-11-30, revised 2026-12-03 for holonic `4550710` and 2026-12-05 for holonic `e2ca387`. |
| [0011](0011-toolkit-patches.md) | Changes to sysml-toolkit are carried in `toolkit/patches/` as a `git format-patch` series against the pinned commit, applied by `scripts/build_toolkit.py` before it builds the bindings, each written as an upstream contribution. Accepted 2026-12-02, revised 2026-12-06: a contribution that adds a feature is one patch carrying its own tests. |
| [0012](0012-metaclass-table.md) | The package ships a table of metaclass IRIs and reference-property ranges generated from OMG's SysML JSON schema, holding names and structural facts and no schema text; a toolkit patch exposing the same data is the fallback. Accepted 2026-12-04. |
| [0013](0013-trace-metadata.md) | The profile defines a `trace` kind for dependencies and `TraceLinks` metadata whose `kind:identifier` keys resolve through `[key-kind]` tables in `weft.toml` to IRIs, emitted under OSLC link properties and a draft `decidedBy` for decision records. The profile ships in the package. Accepted 2026-12-04. |
| [0014](0014-library-package-element-bases.md) | An element owned by a library package is minted under that package's base rather than the project's, so a library's elements have one IRI in every project that imports it. Amends 0009 and 0008. Accepted 2026-12-04. |
| [0015](0015-flexo-mirror-extension.md) | Git is the only integration point. The Flexo MMS mirror (tier 1) is an optional extension in a separate repository, not part of Weft's package; tier 2 stays out of plan. Settles OQ14. Accepted 2026-12-06, revised 2026-12-06 to file the Flexo report. |
