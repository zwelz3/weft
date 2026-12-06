# 0015. The Flexo MMS mirror is an optional extension outside Weft's package

- Status: accepted (2026-12-06; revised 2026-12-06: the Flexo report is to be filed)
- Date: 2026-12-06
- Settles: OQ14 ([zwelz3/weft#16](https://github.com/zwelz3/weft/issues/16))

## Context

Decision [0001](0001-git-is-the-record.md) makes the SysML v2 textual notation in git the record and arranges the features Flexo MMS enables in tiers. At tier 1, a CI step converts each git commit to SysML v2 API JSON and commits it to Flexo, so Flexo holds a one-way mirror of git history. At tier 2, which decision 0001 marks as not planned, changes made in tools that write to Flexo return to git as pull requests. Decision 0001 does not state where the mirror is built.

OQ14 asked which of two long-term architectures Weft commits to. In the first, Flexo is the shared query and integration layer that tools write through. In the second, git is the only integration point and Flexo is a read mirror at most. The adopter's editor, Starforge Kotar, offers a path from graphical editing to git that does not pass through Flexo. In the round trip of [zwelz3/weft#13](https://github.com/zwelz3/weft/issues/13) ([docs/reviews/2026-12-04-kotar-round-trip.md](../reviews/2026-12-04-kotar-round-trip.md)), each of four diagram edits rewrote only the edited element's textual notation (and, for the rename, the three references to it), every state passed the toolkit's strict check, and every declared short name, metadata usage, and comment survived. On that evidence, OQ11 leans toward graphical editing as a tier 0 feature for this adopter.

The OpenMBEE Workshop 2027 submission ([docs/outreach/openmbee-2027-proposal.md](../outreach/openmbee-2027-proposal.md)) addresses the OpenMBEE community.

## Decision

The maintainer decided on 2026-12-06 that Weft commits to the second architecture of OQ14. Git is the record, as decision 0001 states, and the only integration point.

Flexo MMS integration is the optional tier 1 one-way mirror of decision 0001. It is built as an extension in a separate repository, which the maintainer creates. The extension is not part of Weft's package, and Weft does not mirror to Flexo by default. Every core feature works without the extension (AGENTS.md rule 1).

The maintainer's reason for offering the mirror is that the OpenMBEE community, which the 2027 talk addresses, uses Flexo, so an option to mirror a Weft model into Flexo is worth offering to it.

Tier 2 stays out of plan, and so do Flexo as the authoritative store and two-way synchronization between git and Flexo.

The drafted report to the maintainers of flexo-mms-sysmlv2 ([docs/outreach/flexo-sysmlv2-rdf.md](../outreach/flexo-sysmlv2-rdf.md)) is kept as input to the extension. The differences between Weft's graph and Flexo's RDF that it raises are also listed in [docs/graph-contract.md](../graph-contract.md) (Differences from Flexo's RDF) and OQ7.

## What the extension needs from Weft

Each need below is stated elsewhere in the repository, and no record states an interface between Weft and the extension.

- A conversion of each commit to SysML v2 API JSON (decision 0001, tier 1). sysml-toolkit performs that conversion (decision 0002).
- Element identifiers that survive edits (decision 0001, Consequences). Weft's design for them is the toolkit identity patch series (decision 0011, [docs/plans/toolkit-identity-patch.md](../plans/toolkit-identity-patch.md), R11 of [docs/SPEC.md](../SPEC.md)).
- The same source names as Weft's derivation. An element's identifier depends on the source name the toolkit is given (OQ2), and Weft gives each file's path relative to the project root, with `/` separators, read with LF line ends (R2.4). The mirror's element identifiers match the identifiers in Weft's element IRIs only when the extension converts with the toolkit Weft builds (the pinned commit with the patch series of decision 0011) and with those source names.

The holonic backend that reads through Flexo ([zwelz3/holonic#53](https://github.com/zwelz3/holonic/issues/53)) is a change to holonic (AGENTS.md rule 20). How a holon's interior refers to a Flexo snapshot stays open in OQ3.

## Open points

The maintainer decides these interface questions. Point 3 is settled.

1. Which graphs the extension mirrors. Decision 0001's tier 1 row commits the SysML v2 API JSON of each git commit to Flexo, and decision 0002 makes sysml-toolkit the component that converts it. No record states whether Weft's derived graphs (the normative graph and the projection) are also committed to Flexo.
2. How the extension obtains the conversion. Weft states no interface that returns a commit's API JSON from the patched toolkit with R2.4's source names. The extension either calls such an interface, which Weft would then state and test, or repeats the build of decision 0011 and the naming of R2.4 itself.
3. Whether the Flexo report is filed. [zwelz3/weft#16](https://github.com/zwelz3/weft/issues/16) asks that it be filed or withdrawn. This record keeps it as input to the extension. Revised 2026-12-06: the maintainer decided on 2026-12-06 to file the report, and the maintainer files it.

## Consequences

Decision 0001 is unchanged. Its tier 1 row describes what the extension builds, and its tier 2 row stays not planned.

Weft's package carries no Flexo client, no Flexo dependency, and no Flexo test. The mirror step and its tests belong to the extension's repository, so a change to Flexo's API changes only the extension.

The extension depends on Weft's source naming (R2.4) and on the toolkit build (decision 0011). A change to either changes the element identifiers the extension mirrors.

The access control of Flexo MMS, one candidate in [docs/plans/intent-enforcement-spike.md](../plans/intent-enforcement-spike.md), applies only where the extension mirrors a model into Flexo.

OQ14 leaves [docs/OPEN-QUESTIONS.md](../OPEN-QUESTIONS.md). OQ3's Flexo snapshot question, OQ7, OQ9, and OQ11 stay open. The drafted report to the sysml-toolkit maintainers no longer waits on this decision, because decision 0011 replaced it with a patch series.

## Alternatives considered

Flexo integration in Weft's core package. The maintainer kept it out of the package. In the package, a Flexo client and its dependencies would reach every installation, while only teams that run Flexo use them.

No Flexo integration. Rejected by the maintainer, because the OpenMBEE community uses Flexo and an option to mirror a Weft model into it is worth offering.

Two-way synchronization between git and Flexo, or Flexo as the authoritative store. Decision 0001 rejected both. Flexo as the record makes a server deployment a precondition of adoption. Two-way synchronization requires a merge policy for concurrent edits in both stores that neither store's review process covers. In the round trip of zwelz3/weft#13, the adopter's graphical edits reached git as textual notation (OQ11), so the adopter's editing needs no path from Flexo back to git.
