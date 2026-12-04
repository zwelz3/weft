# Profile brief

The profile is the first SysML v2 library package Weft ships. It defines the stereotypes that mark an element as a kind the digital thread tracks (requirement, interface, component, material artifact, and the others listed below), the metadata that carries trace links, and the alignment of each stereotype to BFO and CCO. Every Weft model imports it, and the exported ontology for a model inherits the profile's alignment (open question OQ4). This brief states what is built, from which inputs, and what each part states at minimum.

## Deliverables

| Path | Content |
|---|---|
| `src/weft/library/WeftProfile.sysml` | Library package with the metadata definitions (stereotypes and trace metadata) |
| `ontology/weft-profile-alignment.ttl` | One alignment axiom per stereotype, and the CCO and BFO version IRIs the alignment was written against; moved to [zwelz3/weft#60](https://github.com/zwelz3/weft/issues/60) on 2026-12-04 |
| `src/weft/shapes/weft-profile.ttl` | SHACL shapes for the profile's rules, with the severity of each, including the policy shapes for a requirement's declared short name and verification method (below) |
| `docs/profile.md` | Reference documentation, one entry per stereotype and per trace property |
| `models/profile-corpus/` | A model that uses every stereotype and every trace property |
| Tests | The four checks listed under acceptance criteria |

## Inputs

- Decisions 0001 to 0004, and open questions OQ2 (identity), OQ4 (ontology export), OQ5 (identity and trace links), and OQ10 (projection vocabulary).
- The SysML v2 standard library at the version pinned by sysml-toolkit (decision 0002), in particular the metadata facilities that let a metadata definition specialize a base type. The exact package and feature names are confirmed against the pinned library before writing, since the profile depends on them.
- BFO 2020 (ISO/IEC 21838-2).
- The current CCO release. Its version IRI is recorded in the alignment file, and the license terms of BFO and CCO are checked before either is packaged with Weft.
- The OSLC link properties for requirements, change management, and quality management (`oslc_rm:implementedBy`, `oslc_rm:validatedBy`, `oslc_rm:trackedBy`, and their counterparts), for the trace metadata.
- The example component requested in the data request issue, which the corpus model is built from once it is available.

## Content of each stereotype

Each stereotype entry in `docs/profile.md` states the following, and the profile is incomplete until every entry does.

1. The SysML element kinds it applies to (for example `part def`, `requirement def`, `interface def`, `port def`, `action def`).
2. What an instance of the exported class is. A `part def Pump` stereotyped as a material artifact exports a class whose instances are physical pumps, and the SysML element is a description of them. An entry that leaves this unstated cannot be aligned, because the BFO category depends on it.
3. The BFO category and the CCO class it aligns to, identified by label and IRI.
4. The metadata it requires, and which of those properties a SHACL shape requires at Violation severity.
5. Whether elements carrying it must have a declared short name. Every stereotype for an element the thread links to requires one (OQ2).

## Minimum stereotypes

| Stereotype | Applies to | Instances of the exported class | Candidate alignment | Status |
|---|---|---|---|---|
| Requirement | `requirement def`, `requirement`, and by specialization `concern def` and `concern` | Requirement statements; a usage with a declared short name is one statement, exported as a named individual | CCO prescriptive information content entity (`ont00000965`), with no metadata tag (decision 0008) | Decided |
| Material artifact | `part def`, `part` | Physical objects made to serve a function | CCO material artifact (BFO object) | Candidate |
| Component | `part def`, `part` | Constituents of the system under design, physical or software | A component role (BFO role), with the bearer's CCO class set by an open `bearer` list (decision 0005) | Decided |
| Interface | `interface def`, `port def`, `interface`, `port` | Interface specifications, or with `individual`, realized connections | CCO prescriptive information content entity for specifications, BFO material entity for individuals (decision 0006) | Decided |
| Process | `action def` | Performances of the action | BFO process (decision 0007) | Decided |

The Component, Interface, and Process rows are decided in decisions 0005 to 0007, and the Requirement row in decision 0008. A stereotype is added beyond this table only if the corpus model or the example component needs it.

## Trace metadata

The profile defines one metadata definition for trace links, applied to the element the link concerns, with one feature per OSLC link property. Its features hold an external key (a ticket key, a commit hash, a test identifier). The derivation step resolves each key to an IRI through a per-project configuration that maps a key kind to a base IRI, and emits the OSLC property as an object property; it never emits the key as a literal (AGENTS.md rule 5). The brief's minimum is the three properties above. Rationale links to decision records are designed with this metadata, and whether a decision record is referenced by path, by IRI, or by a declared identifier is part of the same decision.

Decision 0013 settles both. The profile also defines a `trace` kind for dependencies ([zwelz3/weft#17](https://github.com/zwelz3/weft/issues/17)). A key has the form `kind:identifier`, a `[key-kind.<kind>]` table in `weft.toml` names each kind's base, and a fourth feature, `decidedBy`, references decision records by the IRI its key resolves to. The profile and its shapes ship inside the `weft` package, so an installed Weft resolves them without a checkout (AGENTS.md rule 9).

## Policy shapes

Besides the shapes the stereotype decisions require, `src/weft/shapes/weft-profile.ttl` holds four policy shapes for requirements, which the MCP service's `validate` tool reports ([mcp-service.md](mcp-service.md)). A requirement the thread links to has a declared short name, at Violation severity, as decision 0008 states. Three Warning shapes (maintainer, 2026-12-04) apply to every thread requirement, which is a requirement or concern usage other than a verification objective, the requirement a `verify` creates, and a requirement owned by another requirement or concern that has no declared short name of its own. The first two are parts of a verification case, and the third is part of its owner's statement (decision 0008). A thread requirement has a declared short name, so it has a stable IRI before the thread links to it. It has a verification method ([zwelz3/weft#49](https://github.com/zwelz3/weft/issues/49)), which is `VerificationCases::VerificationMethod` metadata on the requirement, on its definition, or on a verification case whose objective verifies it, on that objective, or on a usage of the case. It is verified by a verification case, through a `verify` in the case's objective. A missing method and a missing case are separate gaps: the first says how the requirement is to be verified, and the second whether the model verifies it. Each is a gap the analysis reports rather than a malformed model.

## Acceptance criteria

1. `sysmlv2 check --strict` passes on the profile and on the corpus model.
2. The corpus model uses every stereotype and every trace property, and a test fails if one is unused (AGENTS.md rule 8).
3. Every alignment row the stereotype decisions define (one per stereotype without rows, one per `bearer` value in decision 0005, and one per row of decision 0006's table) has exactly one alignment axiom, every alignment axiom names an existing row, and a test checks both directions.
4. Every property that a shape requires at Violation severity is produced from the corpus model's textual notation by the derivation step (AGENTS.md rule 7).

The tests resolve BFO, CCO, and the profile from files in the package or the checkout, without network access (AGENTS.md rule 9).

## Out of scope

Reasoning over the exported ontology (OQ1), domain library packages beyond the profile, and the projection's own vocabulary (OQ10). The projection is designed after the profile, because its terms are expected to follow the stereotypes.
