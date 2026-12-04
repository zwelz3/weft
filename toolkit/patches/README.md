# Toolkit patch series

`scripts/build_toolkit.py` applies every `*.patch` file in this directory, in name order, with `git apply --index` to sysml-toolkit at the commit `toolkit/pins.toml` pins (decision 0011). Each patch is `git format-patch` output written as an upstream contribution.

A contribution starts with a test-only patch. Its test is in the toolkit's own suite and fails against the pinned commit, so the toolkit's suite with the series applied has known failures until the fix patch for that defect lands. Weft's CI builds the bindings from the patched source and does not run the toolkit's suite.

| Patch | Defect | Weft issue | Kind |
|---|---|---|---|
| `0001-test-parser-dependency-body-annotations.patch` | A dependency's body is parsed and discarded, so an annotation written in it is lost | [zwelz3/weft#72](https://github.com/zwelz3/weft/issues/72) | Test only. `0002` makes its tests pass. |
| `0002-fix-syntax-keep-dependency-body-annotations.patch` | The same | [zwelz3/weft#72](https://github.com/zwelz3/weft/issues/72) | Fix |
| `0003-test-parser-list-expressions-nest-to-the-right.patch` | A list of three or more items is one `,` expression whose `argument` holds two items | [zwelz3/weft#62](https://github.com/zwelz3/weft/issues/62) | Test only. Its test fails until a fix patch for #62 lands. |
