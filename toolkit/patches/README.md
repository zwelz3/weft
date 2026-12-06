# Toolkit patch series

`scripts/build_toolkit.py` applies every `*.patch` file in this directory, in name order, with `git apply --index` to sysml-toolkit at the commit `toolkit/pins.toml` pins (decision 0011). Each patch is `git format-patch` output written as an upstream contribution.

Decision 0011 states how a contribution is structured: a test-only patch whose tests fail against the pinned commit, then the patch that fixes the defect. A contribution that adds a feature is one patch that carries its own tests (decision 0011, revised 2026-12-06). A patch that changes the toolkit's JSON is recorded in [docs/graph-contract.md](../../docs/graph-contract.md) by the pull request that adds it (AGENTS.md rule 3).

| Patch | Defect | Weft issue | Kind |
|---|---|---|---|
| `0001-test-parser-dependency-body-annotations.patch` | A dependency's body is parsed and discarded, so an annotation written in it is lost | [zwelz3/weft#72](https://github.com/zwelz3/weft/issues/72) | Test only. `0002` makes its tests pass. |
| `0002-fix-syntax-keep-dependency-body-annotations.patch` | The same | [zwelz3/weft#72](https://github.com/zwelz3/weft/issues/72) | Fix |
| `0003-test-parser-list-expressions-nest-to-the-right.patch` | A list of three or more items is one `,` expression whose `argument` holds two items | [zwelz3/weft#62](https://github.com/zwelz3/weft/issues/62) | Test only. Its test fails until a fix patch for #62 lands. |
| `0004-feat-py-satisfaction-claims-with-their-verify-verdicts.patch` | The Python bindings have no verification call, so a host can read a `satisfy` claim's `verify` verdict only by parsing the CLI's text | [zwelz3/weft#37](https://github.com/zwelz3/weft/issues/37) | Feature, with its test in the bindings' smoke test. Adds `Session.satisfaction_claims()`. |
