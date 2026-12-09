# 0020. The graph contract's version states compatibility

- Status: accepted (maintainer, 2026-12-09)
- Date: 2026-12-09
- Amends: AGENTS.md rule 3, by the rule for which part of the version a change increments; the section "Versioning of the contract" of [docs/graph-contract.md](../graph-contract.md)

## Context

AGENTS.md rule 3 makes a change to the IRIs Weft mints, the triples it emits, or a property's range a data migration, and [docs/graph-contract.md](../graph-contract.md) increments the contract's version for every such change, independently of the package version. No record states which part of the version a change increments. From 0.2.0 to 0.12.0 every change incremented the minor version, and the patch version stayed 0.

The version therefore orders changes and says nothing about compatibility. Version 0.11.0 emitted a verification case's test keys as `oslc_qm:usesTestScript` in place of `oslc_rm:validatedBy`, and a query for `oslc_rm:validatedBy` on a case returned nothing after it. Version 0.12.0 added the model holon's portal templates and changed no existing triple. Both incremented the minor version, so a consumer reading only the number cannot tell which upgrade needs a migration. On 2026-12-09 two open pull requests, one additive ([zwelz3/weft#143](https://github.com/zwelz3/weft/pull/143)) and one not ([zwelz3/weft#144](https://github.com/zwelz3/weft/pull/144)), both claimed 0.13.0, and the number depended on which merged first.

Semantic versioning leaves a 0.x version without compatibility rules. Cargo's convention for 0.x versions treats the minor version as the incompatible part and the patch version as the compatible part.

## Decision

While the contract's major version is 0, a change increments the version by its compatibility:

| Change | Increment |
|---|---|
| Not additive: an IRI pattern, an emitted triple pattern, a term, a term's domain or range, or the reading of a configuration key changes or is removed; a shipped shape or query of an intent changes | Minor version, with the patch version reset to 0 |
| Additive, as defined below | Patch version |
| Text of the contract that changes no emitted triple, no IRI, and no rule, such as documentation of existing behavior | None |

A change is additive when every triple the previous version emitted for a given input is still emitted for that input, and every new triple uses a term the previous version did not emit or has as its subject a node the previous version did not emit. A configuration key is additive when a file without it is read as before. Under this definition a query or shape that names only terms of the previous version returns its previous results, plus results about new nodes. A consumer that enumerates every property of a resource, or validates with `sh:closed`, is not protected by it.

Each "Changes from" entry in the contract states whether the increment is additive or not additive, and why. A pull request that changes the contract states the kind of increment; the number is fixed against the version on `main` when it merges.

Past versions are not renumbered. Version 0.13.0 or 0.12.1, whichever comes next, is the first that follows this record.

From 1.0, the major version takes the role the minor version has here. Whether breaking changes are then batched into designated releases, as specl's rule 2 batches them, is decided with the 1.0 criteria ([docs/plans/release-1.0.md](../plans/release-1.0.md)).

## Consequences

- A consumer upgrades across patch versions without reading the changes, unless it enumerates properties or uses closed shapes, and reads the "Changes from" entries before crossing a minor version.
- Two concurrent pull requests of different kinds no longer claim the same number. Two of the same kind still do, and the second to merge takes the next number.
- The author of a change judges whether it is additive, and the independent review checks that judgment against the definition above.
