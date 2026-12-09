# Appendix: round trip through a browser-based SysML v2 editor

**Status.** Material removed from the draft technical paper for the OpenMBEE Workshop 2027 (OMBEE27) and kept in the repository on the maintainer's ruling of 2026-12-06. It reports a completed spike, read from its record [3].

**Repository state.** Weft `main` at `f0a6188`, read on 2026-12-09 [1]. sysml-toolkit 0.13.0 at commit `c8d256b`, built without patches for the spike [3].

**Citation.** The paper does not cite this appendix.

**Editor.** The editor is Starforge Kotar, STANDARD edition 1.2.8-1 [3]. The paper describes it only as a commercial browser-based SysML v2 editor and does not name it.

An edit made in a graphical editor is an ordinary edit to the model, and a thread link survives it only if the edit leaves the linked element's identity intact. A spike made four diagram edits in the public STANDARD edition of a commercial browser-based SysML v2 editor (add a part, rename a part definition, move a part definition to another package, and add a `satisfy` claim) [3]. The editor wrote each edit to a linked folder, an origin-private file system directory standing in for a folder on disk. The spike's driver copied the folder's files into the checkout after each edit, and git committed them outside the editor.

Each edit rewrote only the edited element and the references to it, and every resulting state passed `sysmlv2 check --strict` [3]. Every declared short name, metadata usage, and comment of the original model survived the four edits. The rename and the move replaced the identifiers of the edited element, of the elements it owns, and of the membership through which its package owns it, and left every other identifier unchanged. The declared short name therefore carried identity through those two edits, and the toolkit's identifier did not (OQ11 [2]).

The result has three limits. It covers the STANDARD edition only. It covers a linked folder whose files the spike's driver copied into the checkout, and not a folder on disk chosen in the browser's directory picker. It did not test the ENTERPRISE edition's commit to GitLab, which is the adopter's path, so it says nothing about that path [2, 3].

## Sources

1. Weft. `https://github.com/zwelz3/weft`, `main` at commit `f0a618877f0eabcfd915b8a993670c4862b294e1`. Apache-2.0.
2. Weft open questions. `docs/OPEN-QUESTIONS.md` in [1], OQ11 (graphical editing and tier 2).
3. The round-trip record for `https://github.com/zwelz3/weft/issues/13`, merged in `https://github.com/zwelz3/weft/pull/69` on 2026-12-05, `docs/reviews/2026-12-04-kotar-round-trip.md` in [1], with the model, the four committed diffs, the identity summary, and the browser driver under `spike/kotar/` in [1].
