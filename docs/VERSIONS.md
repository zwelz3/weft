# Versions reviewed

The version of each project Weft depends on or was designed against, the commit it is pinned or was reviewed at, and how it was reviewed (AGENTS.md rule 12). A test compares the pins here with the decisions that set them.

| Project | Version | How it was reviewed |
|---|---|---|
| [sysml-toolkit](https://github.com/Open-MBEE/sysml-toolkit) | 0.13.0, pinned at `c8d256bdf6638d3f867e61850df332da43a0f9e9` with SysML-v2-Release at `de1070ae8e79c21532b8004fc663d47b35d0e9fa` (decision 0002) | First from a source archive of `main` with no commit hash recorded, then from a clone at `821221767c3c56cb1ebe7da22666197a47c9c645`, built with Rust 1.97 and run against SysML-v2-Release `de1070ae8e79c21532b8004fc663d47b35d0e9fa` (fetched with `git submodule update --init spec-refs/SysML-v2-Release`). The probe's results are in [docs/plans/adopter-capabilities.md](plans/adopter-capabilities.md). Release 0.13.0 was built from a clone at `c8d256bdf6638d3f867e61850df332da43a0f9e9` with Rust 1.98.1 on 2026-12-02; its bindings accept `graph_format`, and spike 1's measurements were not re-run on it. |
| [flexo-mms-sysmlv2](https://github.com/Open-MBEE/flexo-mms-sysmlv2) | Commit `61d1c9da77e1f0eebd4734290b8bb04fb04162f0` | Clone |
| [holonic](https://github.com/zwelz3/holonic) | `main`, reviewed at `d8d1758752827c35fc6781e89e01557b6e5e1825` after the 0.8.0 release; pinned at `067f5ea2bdeeb2f7415593def90188b213d029f3`, the merge of #56 (decision 0003) | Clone and source archive |
| [OpenSysML](https://github.com/Open-MBEE/OpenSysML) | Documentation only; `main` was at `a5bd7eb7d8462ff1308cfab7b1046f58245e3d53` on 2026-10-08 | README on pkg.go.dev, which is not tied to a commit; opensysml.org was unreachable from the session that reviewed it |
