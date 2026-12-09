# Requirement-to-test link recovery

This is the measurement that evidence item 11 of [docs/outreach/openmbee-2027-proposal.md](../../outreach/openmbee-2027-proposal.md) commits to (section Measurement), built for [zwelz3/weft#127](https://github.com/zwelz3/weft/issues/127). An agent lists, for each ComQueue requirement, the unit tests that verify it, from one of three sources. The proposal fixes the task, the ground truth, the arms, the controls, and the metrics. `parameters.toml` records the parameters the maintainer fixes before the first run, and `scripts/measurement.py` assembles the inputs, runs the arms, and scores the runs.

## Files

| File | Content | Committed |
|---|---|---|
| `parameters.toml` | The parameter record: the model, the Claude Code version and flags, the runs per arm, the ground truth, the prompt, and each arm's tools and inputs | Before the first run |
| `results.json` | The scored runs, written by `scripts/measurement.py score` | After the runs |
| `review.toml` | The hand review of each proposed link outside the ground truth, as `confirmed` or `unconfirmed` | After the runs |

The transcripts are run logs, so they stay out of the repository (AGENTS.md rule 15). The runner writes them to a directory outside the repository, and `scripts/measurement.py pack` writes that directory into one archive, which the maintainer keeps. `results.json` records the commit of `parameters.toml` that every run was made under, and the runner refuses a record that differs from its last commit, so the record's commit precedes every result.

## Arms

| Arm | Inputs | Tools |
|---|---|---|
| `A-gap` ("Without serve" level) | In the prompt: `weft report fprime-measurement`, the gap query's output, and the stripped test source. Through the service: the model at `fprime-measurement` | The Weft MCP service (`weft mcp`) only: `check`, `describe_element`, `list_members`, `render_view`, and `validate`. `apply_transformation` is withheld, because the run must not change the model |
| `A-service` ("Full" level) | In the prompt: the stripped test source. Through the service: the verification task answer | The Weft MCP service only. The arm is marked not ready and runs only once the Full level ships ([zwelz3/weft#40](https://github.com/zwelz3/weft/issues/40), [zwelz3/weft#43](https://github.com/zwelz3/weft/issues/43)) |
| `B` | `Svc/ComQueue/docs/sdd.md` and the stripped test source, in the working directory | `Read`, `Grep`, and `Glob`, confined to the working directory |
| `C` | `data/fprime-comccsds/` without every `trace/` directory, `README.md`, `source/Svc/ComQueue/docs/sdd.md`, and `source/Svc/ComQueue/test/`, with the stripped test source at its place in `source/`, in the working directory | `Read`, `Grep`, and `Glob`, confined to the working directory |

The stripped test source is `ComQueueTestMain.cpp` and `ComQueueTester.cpp` at F Prime `433db6e` without their `REQUIREMENT(...)` and `COMMENT(...)` lines (`data/fprime-comccsds/README.md`, Stripped test source). Arm C excludes every `trace/` directory, not only the top-level one, because `at/fbdc473/trace/tests.csv` lists the 26 tests at `fa2fe56`'s parent, and the 31 tests of the stripped source minus those 26 are the five ground-truth tests of SVC-COMQUEUE-013.

The ref `fprime-measurement`, recorded in `models/fprime-comccsds/weft.toml`, is the model on `main` with the verification case `ComQueueVerification::comQueueUnitTests` naming the 31 tests in the order the test source declares them. On `main` the case names the 26 tests of `fa2fe56`'s parent first and the five SVC-COMQUEUE-013 tests last, an order that would separate the five. The ref pairs the dictionary at `fa2fe56` (`dictionary-fa2fe56-fprime-measurement`) and the test inventory derived from the stripped source (`test-inventory-433db6e-stripped`, `data/fprime-comccsds/stripped/trace/tests.csv`), so no tag or `COMMENT` line reaches arm A. The service in arm A serves a git repository that `scripts/measurement.py inputs` makes from the ref's `.sysml` files and `weft.toml` alone.

`scripts/measurement.py inputs` stops when an arm's inputs hold a path under a `trace` directory, a `REQUIREMENT(` or `COMMENT(` call, the header line of a trace table of the dataset, or a test that the traceability report traces by its tag (`(tag)`). `src/weft/test/test_measurement.py` asserts the same of the assembled inputs.

## Controls

Every arm runs `claude-opus-5-5` through Claude Code in headless mode, with the version and the flags `parameters.toml` records and the same prompt apart from the description of the inputs. The runner passes the prompt on standard input. For each run it starts Claude Code in the arm's working directory with a new, empty home directory, which it removes after the session, so no user setting, instruction file, or memory reaches the session. `--restricted` ignores the user, project, and local settings files and confines the file tools to the working directory, and `--strict-mcp-config` admits only the MCP configuration the runner writes. The runner refuses to start when an instruction file (`CLAUDE.md`, `CLAUDE.local.md`, or `AGENTS.md`) lies in an arm's working directory or above it.

The runner reads each session's init event and sets the run aside, and stops, when the model, the Claude Code version, the source of the API key, the tools offered, or the MCP servers differ from the record. The record's flags were checked against `claude --help` of Claude Code 2.1.340, and the init event of each ready arm was read from that version with no model reachable: arm `A-gap` is offered the five service tools and the `weft` server, connected, and arms B and C are offered `Glob`, `Grep`, and `Read` and no server.

## Metrics

`scripts/measurement.py score` computes, for each run and each arm:

- recall: the share of the 9 ground-truth links the run proposed;
- the links proposed for SVC-COMQUEUE-011 to 013 outside the ground truth, which `review.toml` marks `confirmed` or `unconfirmed` by hand, and any test that the stripped source does not declare;
- context consumed: the input tokens of the largest model request (cached tokens included), the input and output tokens over the run, and the number of requests;
- tool calls, by tool.

A run's answer is the last fenced `json` block of its final message. A run that gives no such block has recall 0. A run whose session ended with an error or a timeout is set aside as `run-NN.failed-K` and is not scored, and `results.json` lists it.

## Running the measurement

The runs take place on the maintainer's machine, in the repository's devcontainer, with the `dev` environment of pixi. The key comes from 1Password and reaches the runner only as the environment variable `ANTHROPIC_API_KEY`.

1. Install Claude Code in the devcontainer. Set `status = "fixed"` in `parameters.toml`, and update `[runtime] version` to the output of `claude --version` if it differs, with the flags rechecked against `claude --help` (`test_the_records_flags_are_claude_codes_flags` does this when that version is installed). Commit the record.
2. Assemble the inputs outside the repository:

   ```sh
   pixi run -e dev python scripts/measurement.py inputs ~/weft-measurement/inputs
   ```

3. Write an env file outside the repository that holds the 1Password reference and no secret, for example `~/weft-measurement/measurement.env`:

   ```sh
   ANTHROPIC_API_KEY=op://<vault>/<item>/credential
   ```

4. Run the arms under `op run`. The 1Password CLI runs in WSL, outside the devcontainer, where it can use the 1Password desktop app on Windows to sign in, and `docker exec -e ANTHROPIC_API_KEY` passes only that variable into the container:

   ```sh
   op run --env-file ~/weft-measurement/measurement.env -- \
     docker exec -e ANTHROPIC_API_KEY -w /workspaces/weft <container> \
     pixi run -e dev python scripts/measurement.py run \
       /home/vscode/weft-measurement/inputs /home/vscode/weft-measurement/transcripts
   ```

   Inside the container, the inputs and transcripts directories are paths of the container. The runner skips the runs that already completed, so the same command resumes after a stop. `--arm A-gap` and the other arms can be run one at a time.

5. Score the runs and pack the transcripts:

   ```sh
   pixi run -e dev python scripts/measurement.py score ~/weft-measurement/transcripts \
     --out docs/measurements/requirement-test-links/results.json
   pixi run -e dev python scripts/measurement.py pack ~/weft-measurement/transcripts \
     ~/weft-measurement/transcripts.tar.gz
   ```

   `pack` stops when a file holds the value of `ANTHROPIC_API_KEY`, so run it under `op run` too to have that check.

6. Review each link `results.json` lists outside the ground truth, record the verdicts in `review.toml`, and score again:

   ```toml
   [[link]]
   requirement = "SVC-COMQUEUE-011"
   test = "Nominal.Send"
   verdict = "unconfirmed"
   ```
