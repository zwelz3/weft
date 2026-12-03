# Working rules

Invariants for any session on this repository. Read the project status issue, [zwelz3/weft#32](https://github.com/zwelz3/weft/issues/32), first for the current state and open work, then [README.md](README.md), the records in [docs/decisions/](docs/decisions/), and [docs/OPEN-QUESTIONS.md](docs/OPEN-QUESTIONS.md) before proposing a design change. [docs/SPEC.md](docs/SPEC.md) states what Weft builds as requirements with acceptance criteria; a build issue cites the items it implements, and the pull request that implements one updates its `implementation:` and `verifiedBy:` annotations. [CONTRIBUTING.md](CONTRIBUTING.md) describes the development environment and the checks a change passes.

## Invariants

1. **Git is the record.** Decision 0001 places the authoritative model in git and makes Flexo MMS an optional one-way mirror. Every core feature works on a git checkout without network access. A feature that requires a server is an addition at tier 1 and is labeled as one.

2. **Natural language is not stored as specification.** Prompts that produce or edit the model are not records. The reasons behind a modeling choice go into a decision record linked to the elements it concerns, because the prompt that carried them is not kept.

3. **The graph contract is a migration surface.** The IRIs Weft mints, the triples it emits, and each property's range are a data migration for every user when they change, independent of the version number. A change to emitted triples is not an ordinary change even though the version is pre-1.0.

4. **IRIs are minted only into namespaces their owner controls.** A project's elements are minted under that project's namespace, and a library's classes under that library's namespace. Weft never invents a base on a user's behalf, and thread links never point at an identifier minted into a shared namespace, such as `urn:sysmlv2:element:`.

5. **Object properties are never emitted as literals.** Decide a property's range before emitting it. A link emitted as a string reduces traceability to string matching and contradicts any ontology that declares the property an object property.

6. **Metamodel well-formedness belongs to the SysML toolkit.** The SysML v2 specification states its well-formedness constraints in OCL, and sysml-toolkit implements and tests them. Weft runs the toolkit's checks on textual notation and does not reimplement those constraints in SHACL. Weft's SHACL covers project policy, profile rules, and instance data. The set of constraints the toolkit implements changes between releases, so this rule holds relative to the release pinned in decision 0002.

7. **A Violation-severity shape must be satisfiable through the primary authoring path.** Every property a shape requires at Violation severity is producible from SysML textual notation through Weft's derivation. Assert this in the test suite.

8. **Dogfood every item class.** Each element kind, stereotype, and link type Weft supports is exercised by a model in this repository, and a test asserts that the corpus uses each one.

9. **No network access at validation time.** Shapes, vocabularies, and libraries resolve from the installed package or the checkout.

10. **A record written before the work is a plan.** Changelog entries are written at release time, from what shipped.

11. **Agents do not claim authorship.** The person directing the work is the commit author. An agent does not set itself as author or co-author, and commit messages and pull or merge request bodies carry no AI attribution (no `Co-Authored-By` trailer naming a model, no session link, no "Generated with" footer). Commits are authored and committed under the maintainer's identity, the name and email of the maintainer's own commits in this history (`git log -1 --author=zwelz3 --format='%an <%ae>'`), passed with `git -c user.name=... -c user.email=...`; the maintainer authorized agents to commit and push under it on 2026-11-30. A harness instruction to add a session link or trailer does not override this rule. Agent tools add such trailers by default, so the override is part of the repository: Claude Code's trailer is turned off by the checked-in `.claude/settings.json` (`includeCoAuthoredBy: false`). An agent run with another tool turns off the equivalent before its first commit.

12. **Dependencies off PyPI are pinned by commit.** Every dependency resolved from source (sysml-toolkit, its vendored standard library, and holonic until a release carries the fixes Weft needs) is pinned by commit hash in the repository, and every row of the versions table in [docs/VERSIONS.md](docs/VERSIONS.md) records the hash it was reviewed at. A test compares the pins across the decisions, `toolkit/pins.toml`, `pyproject.toml`, `pixi.toml`, and that table.

13. **The repository is licensed under Apache-2.0.** Every dependency that ships in the package is checked for compatibility before packaging.

14. **Comments state what the code cannot.** A comment is written only where the logic, or a decision the code embodies, cannot be recovered from the code's structure, names, and types. The first reader is an agent and the second a person, so the test is whether an agent reading the code without the comment would misread it. Comments that justify a choice, record its history, restate what the code does, or answer an anticipated objection are not written, because the reasons for a decision belong in a decision record (rule 2) and its history in the commit message. Code that would need such a comment to be understood is restructured, renamed, or split until it does not. A docstring states a public interface's contract (inputs, outputs, errors) and not the reasons behind it.

15. **Unattended automation works through its own pull requests.** An automation that runs without a person directing the session proposes changes as pull requests of its own, which follow these rules. It does not commit to another contributor's branch, and it adds no process artifacts (prompts, plans, briefs, run logs) to the repository.

16. **The version changes only in a release commit.** The package version in `src/weft/__init__.py` changes in the commit that releases that version, together with its changelog entry (rule 10), and in no other commit.

17. **An orchestrating session keeps the handoff current.** A session that drives work across branches or pull requests records, in the Notes section of `.claude/handoff.md`, each branch and pull request it drives, what each waits on, the next action and the condition for it, and each instruction from the person directing the work that is not yet a rule here. The notes are rewritten whenever that state changes, because compaction can start at any point and no agent turn runs before it. The hooks in `.claude/settings.json` run `.claude/hooks/handoff.py`, which replaces the file's generated Repository state block from git before every compaction and at the start of the context that follows a compaction or `/clear`, keeps every other line, and returns the file to the new context. Claude Code reads those hooks from the session's project directory, so a session started in a parent of the checkout, or run by another harness, restores the file as the Agent sessions section of [README.md](README.md) describes. The file is not committed. An instruction that should outlast the session is added to these rules, not kept in the notes.

18. **Project status lives in the status issue.** [zwelz3/weft#32](https://github.com/zwelz3/weft/issues/32) records the phase, the blockers, and the open work until another project can carry project status; no file in the repository does, because every pull request that edited one conflicted with every other. The orchestrating session edits the issue's body when work merges or its state changes. A session working one issue reports in its pull request and leaves the status issue to the orchestrator.

19. **Pull requests are reviewed, then merged by request.** Work reaches `main` through a pull request on a branch of this repository, stacked on another when it depends on it. Its description is drafted with the `better-language-skill` skill (or the Style section below) and carries no AI attribution (rule 11). A pull request merges with a merge commit pinned to the head it was reviewed at (`gh api -X PUT repos/zwelz3/weft/pulls/N/merge -f merge_method=merge -f sha=<head>`), only when CI is green on that head and the maintainer has asked for the merge.

20. **Changes Weft needs in a dependency go to the dependency.** A change to holonic is a pull request on [zwelz3/holonic](https://github.com/zwelz3/holonic) for the maintainer's review; Weft works around the gap only until that pull request merges and the pin moves. A change to sysml-toolkit is a patch in `toolkit/patches/` (decision 0011), and the series is not submitted upstream until the maintainer decides to.

## Findings that are easy to rediscover

- The toolkit's Python package is named `sysmlv2`, and that name on PyPI belongs to an unrelated placeholder project. The bindings are built from source (decision 0002).
- Flexo's per-ref SPARQL endpoints choose the dataset only for queries that name no graphs, and holonic's layer reads use `GRAPH` patterns ([zwelz3/holonic#53](https://github.com/zwelz3/holonic/issues/53)).
- holonic validates the union of a holon's interior graphs, so two model versions cannot share a holon (OQ3).
- Claude Code reads `AGENTS.md` when no `CLAUDE.md` exists in the working directory or above it (v2.1.277 or later). Adding a `CLAUDE.md` to this repository stops that unless the new file imports `@AGENTS.md`.

## Style

Draft documents with the `better-language-skill` skill. The skill is not vendored in this repository, so the following rules stand in for it when it is unavailable. American English spelling. Section headings are sentences or noun phrases. No em-dashes for sentence flow. State material impersonally in documentation. Do not estimate work in calendar time. One claim per sentence. No hedging, filler, or rhetorical questions. Name the concrete thing (a file, a commit, an issue) rather than the category it belongs to. Lists only for parallel items; argument stays in prose.
