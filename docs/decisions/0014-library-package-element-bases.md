# 0014. Elements of a library package are minted under the package's base

- Status: accepted (2026-12-04)
- Date: 2026-12-04
- Amends: [0009](0009-iri-bases.md), [0008](0008-requirement-stereotype.md)

## Context

Decision 0009 gives a library package's exported classes and properties the package's configured base and every other element of a project the project's base. Graph contract 0.2.0 applied the second row to the elements of a library package that a project's sources contain: they were minted under the project's base.

The profile (decision 0013) is a library package that every project imports as the packaged source `weft/library/WeftProfile.sysml`. Under contract 0.2.0 one profile element, such as `WeftProfile::TraceLinks` or the `BearerKind` value `material`, had a different IRI in every project that imported it. Two projects' graphs could not be joined on the profile's IRIs, and a consumer had to match on qualified names instead. Weft also minted copies of its own elements into each user's namespace, while decision 0009 states that the profile is a namespace Weft mints into and AGENTS.md rule 4 places a library's terms in the library's namespace.

## Decision

The maintainer decided on 2026-12-04 that an element owned by a library package, directly or through intermediate owners, is minted under the base configured for the nearest library package that owns it. The minting patterns are unchanged: `{package base}requirement/{short name}` for a requirement or concern with a declared short name, and `{package base}element/{elementId}` for any other element. The library package itself is minted under its own base. A source belongs to a library package as a whole when the owned relationships of its root namespace, other than imports and the memberships of comments and documentation, are exactly one membership, whose owned member is a library package. The root namespace of such a source, and the elements it owns outside the package (the membership that holds the package, the imports, and the comments and documentation with their memberships), are minted under the package's base (maintainer, 2026-12-04). A root namespace that also owns another member, such as a part definition, a second package, a package that is not a library package, or an alias, is minted under the project's base. Every other element of a project's sources is minted under the project's base.

Ownership is read from each element's `owner` and each relationship's `owningRelatedElement` in the toolkit's JSON.

| Element | IRI base |
|---|---|
| An element of the OMG standard library | OMG's normative element identifier, as decision 0009 states |
| A class or property exported from a library package | The base configured for that library package, as decision 0009 states |
| An element owned by a library package in a project's sources | The base configured for the nearest owning library package |
| The root namespace of a source that belongs to a library package as a whole, and the elements it owns outside the package | The base configured for that library package |
| Any other element of a project | The base configured for the project |

## Consequences

The profile's elements have one IRI in every project, because the profile's base is fixed by the configuration shipped with it and its element identifiers are rooted in the fixed source name. A query across projects joins on those IRIs. The profile's source holds only `WeftProfile`, so no element of it is minted under a project's base (AGENTS.md rule 4).

The rule covers every library package, not only the profile. The stand-in model's `PumpLibrary` and `StandInProfile` elements move from the project's base to the bases their configuration names, and so do the elements of the F Prime model's `FprimeDictionary`, `Fw`, `Svc`, and `Svc::Ccsds`. An element of `Svc::Ccsds` takes the base of `Svc::Ccsds`, the nearest library package that owns it. A library package that a project keeps among its own sources has element identifiers rooted in that project's source name, so two projects that copy the same library file to different paths still mint different `elementId`s. Stable identity across such copies needs a fixed source name, as the profile has, or the identity scheme the toolkit patch plan describes ([docs/plans/toolkit-identity-patch.md](../plans/toolkit-identity-patch.md)).

The profile's base is a draft (`https://example.org/weft/profile/`) until [zwelz3/weft#15](https://github.com/zwelz3/weft/issues/15) fixes Weft's domain, so the profile's element IRIs move once when that domain is chosen.

This is a change to emitted IRIs (AGENTS.md rule 3), recorded in graph contract 0.4.0.

## Alternatives considered

The project's base for every element of a project's sources, as contract 0.2.0 had it. Rejected by the maintainer because one profile element would have a different IRI in every project, which makes the IRIs ambiguous.

The package's base for the profile only. Rejected because the ambiguity applies to any library package that several projects import, and one rule for every library package is simpler to state and to test.

For the root namespace of the profile's source, the base of every packaged source rather than of the library package it holds. Rejected because the toolkit's JSON does not record the source an element came from, so the derivation would need that information passed beside the elements, while the root namespace's single library package is in the JSON already.
