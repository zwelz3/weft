"""The measurement of requirement-to-test link recovery (zwelz3/weft#127).

Evidence item 11 of ``docs/outreach/openmbee-2027-proposal.md`` (section
"Measurement"). ``docs/measurements/requirement-test-links/README.md`` states
the procedure and ``parameters.toml`` beside it is the parameter record.

Usage::

    python scripts/measurement.py strip OUT
    python scripts/measurement.py inventory
    python scripts/measurement.py inputs INPUTS [--arm ARM]... [--library DIR]
    python scripts/measurement.py run INPUTS TRANSCRIPTS [--arm ARM]... [--runs N]
    python scripts/measurement.py score TRANSCRIPTS [--out FILE] [--review FILE]
    python scripts/measurement.py pack TRANSCRIPTS ARCHIVE

``strip`` writes the stripped test source under ``OUT``: the two ComQueue
test files of ``data/fprime-comccsds/source/`` without their
``REQUIREMENT(...)`` and ``COMMENT(...)`` lines, at their F Prime paths.
``inventory`` rewrites ``data/fprime-comccsds/stripped/trace/tests.csv``, the
test inventory derived from the stripped source. ``inputs`` assembles each
arm's inputs under ``INPUTS`` from the repository's ``HEAD`` and stops when an
arm's inputs hold a tag, a ``COMMENT`` line, or a trace table. ``run`` runs
each arm the number of times the record fixes with Claude Code in headless
mode and writes each run's transcript and proposed links under
``TRANSCRIPTS``; it reads the API key only from ``ANTHROPIC_API_KEY``.
``score`` scores the runs against the ground truth and writes the results.
``pack`` writes the transcripts into one archive. ``INPUTS``, ``TRANSCRIPTS``,
and ``ARCHIVE`` must be outside the repository.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from statistics import mean
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "fprime-comccsds"
TEST_MAIN = "Svc/ComQueue/test/ut/ComQueueTestMain.cpp"
TEST_SOURCES = (TEST_MAIN, "Svc/ComQueue/test/ut/ComQueueTester.cpp")
STRIPPED_INVENTORY = DATA / "stripped" / "trace" / "tests.csv"
INVENTORY_COLUMNS = ("test", "file", "requirements")
RECORD = ROOT / "docs" / "measurements" / "requirement-test-links" / "parameters.toml"
REVIEW = RECORD.with_name("review.toml")
MODEL_DIRECTORY = "models/fprime-comccsds"
CONFIGURATION = f"{MODEL_DIRECTORY}/weft.toml"
MODEL_SOURCES = f"{MODEL_DIRECTORY}/*.sysml"
LIBRARY_VARIABLE = "WEFT_SYSML_LIBRARY"
KEY_VARIABLE = "ANTHROPIC_API_KEY"
MANIFEST = "manifest.json"
WORKDIR = "workdir"
DOCUMENTS = "documents"
MODEL = "model"
GAP_REPORT = "gap-report.md"
STREAM = "stream.jsonl"
RUN = "run.json"
HOME = "home"
ARMS = ("A-gap", "A-service", "B", "C")
AGENT_INSTRUCTIONS = ("CLAUDE.md", "CLAUDE.local.md", "AGENTS.md")
GIT_IDENTITY = ("-c", "user.name=measurement", "-c", "user.email=measurement@example.org")

STRIPPED_LINE = re.compile(r"^[ \t]*(?:REQUIREMENT|COMMENT)\(.*\);[ \t]*\r?\n", re.MULTILINE)
STRIPPED_CALL = re.compile(r"\b(?:REQUIREMENT|COMMENT)\s*\(")
TEST_DECLARATION = re.compile(r"^TEST\((\w+),\s*(\w+)\)", re.MULTILINE)
TEST_BLOCK = re.compile(r"^TEST\((\w+),\s*(\w+)\)\s*\{(.*?)^\}", re.MULTILINE | re.DOTALL)
TAG = re.compile(r'REQUIREMENT\("([^"]+)"\)')
TRACED_BY_TAG = "(tag)"
JSON_BLOCK = re.compile(r"```json[ \t]*\n(.*?)\n[ \t]*```", re.DOTALL)
REQUIREMENT_ID = re.compile(r"SVC-COMQUEUE-\d{3}")

C_EXCLUDED = ("README.md", "source/Svc/ComQueue/docs/sdd.md", "source/Svc/ComQueue/test/")
"""Paths of ``data/fprime-comccsds/`` that arm C does not receive, besides every ``trace``
directory; a path ending in ``/`` excludes the directory."""


class MeasurementError(ValueError):
    """The measurement cannot proceed on what it was given."""


def test_names(text: str) -> list[str]:
    """Return the ``Suite.Name`` of each ``TEST(Suite, Name)`` in ``text``, in source order."""
    return [f"{suite}.{name}" for suite, name in TEST_DECLARATION.findall(text)]


def strip_text(text: str) -> tuple[str, int]:
    """Return ``text`` without its ``REQUIREMENT(...)`` and ``COMMENT(...)`` lines, and how many
    lines were removed.

    Raises:
        MeasurementError: A ``REQUIREMENT`` or ``COMMENT`` call is left that is
            not a line of its own, or the test declarations changed.
    """
    stripped, removed = STRIPPED_LINE.subn("", text)
    left = STRIPPED_CALL.search(stripped)
    if left is not None:
        line = stripped.count("\n", 0, left.start()) + 1
        raise MeasurementError(f"line {line} keeps a REQUIREMENT or COMMENT call")
    if test_names(stripped) != test_names(text):
        raise MeasurementError("stripping changed the test declarations")
    return stripped, removed


def stripped_sources(source: Path = DATA / "source") -> dict[str, str]:
    """Return the stripped text of each test source under ``source``, by its F Prime path."""
    texts = {}
    for path in TEST_SOURCES:
        with (source / path).open(encoding="utf-8", newline="") as file:
            texts[path] = strip_text(file.read())[0]
    return texts


def write_text(target: Path, text: str) -> Path:
    """Write ``text`` to ``target`` as UTF-8 without newline translation and return ``target``."""
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8", newline="") as file:
        file.write(text)
    return target


def write_stripped(out: Path, source: Path = DATA / "source") -> list[Path]:
    """Write the stripped test source under ``out`` at its F Prime paths and return the files."""
    return [write_text(out / path, text) for path, text in stripped_sources(source).items()]


def inventory_table(test_main: str) -> str:
    """Return the test inventory table of a test main source, as ``generate.py`` writes it."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(INVENTORY_COLUMNS)
    for suite, name, body in TEST_BLOCK.findall(test_main):
        writer.writerow((f"{suite}.{name}", TEST_MAIN, ";".join(TAG.findall(body))))
    return buffer.getvalue()


def git(*arguments: str, cwd: Path = ROOT) -> str:
    """Return the standard output of a git command run in ``cwd``.

    Raises:
        MeasurementError: The command fails; the message carries its standard error.
    """
    completed = subprocess.run(
        ["git", *arguments], cwd=cwd, capture_output=True, text=True, check=False
    )
    if completed.returncode:
        raise MeasurementError(f"git {' '.join(arguments)}: {completed.stderr.strip()}")
    return completed.stdout


def outside_repository(path: Path, role: str) -> Path:
    """Return ``path`` resolved.

    Raises:
        MeasurementError: ``path`` is inside the repository.
    """
    resolved = path.resolve()
    if resolved == ROOT or ROOT in resolved.parents:
        raise MeasurementError(f"the {role} directory {resolved} is inside the repository")
    return resolved


@dataclass(frozen=True)
class Arm:
    """One arm of the parameter record."""

    name: str
    ready: bool
    inputs: str
    """The prompt's description of the arm's inputs."""
    tools: tuple[str, ...]
    """The built-in tools Claude Code offers, by ``--tools``."""
    mcp: bool
    """Whether the arm is served the Weft MCP service on the measurement ref's model."""
    allowed: tuple[str, ...]
    disallowed: tuple[str, ...]
    ref: str | None
    """The recorded ref whose model and gap query arm A receives."""

    @property
    def offered(self) -> set[str]:
        """The tools Claude Code must report as offered at the start of a run."""
        mcp_tools = {tool for tool in self.allowed if tool.startswith("mcp__")}
        return set(self.tools) | mcp_tools


@dataclass(frozen=True)
class Record:
    """The parameter record (``parameters.toml``)."""

    path: Path
    status: str
    model: str
    program: str
    version: str
    arguments: tuple[str, ...]
    timeout: int
    runs: int
    prompt: str
    ground_truth: dict[str, frozenset[str]]
    arms: dict[str, Arm]

    @property
    def links(self) -> frozenset[tuple[str, str]]:
        """The ground-truth links, as ``(requirement, test)`` pairs."""
        return frozenset(
            (requirement, test)
            for requirement, tests in self.ground_truth.items()
            for test in tests
        )

    def arm(self, name: str) -> Arm:
        """Return the arm ``name``.

        Raises:
            MeasurementError: The record has no such arm.
        """
        if name not in self.arms:
            raise MeasurementError(f"the record has no arm {name!r}; it has {sorted(self.arms)}")
        return self.arms[name]


def read_record(path: Path = RECORD) -> Record:
    """Read the parameter record at ``path``.

    Raises:
        MeasurementError: A required key is missing.
        OSError: The file cannot be read.
    """
    with path.open("rb") as file:
        data = tomllib.load(file)
    try:
        arms = {
            name: Arm(
                name,
                bool(entry["ready"]),
                entry["inputs"].strip(),
                tuple(entry.get("tools", ())),
                bool(entry.get("mcp", False)),
                tuple(entry.get("allowed-tools", ())),
                tuple(entry.get("disallowed-tools", ())),
                entry.get("ref"),
            )
            for name, entry in data["arm"].items()
        }
        return Record(
            path,
            data["status"],
            data["model"]["id"],
            data["runtime"]["program"],
            data["runtime"]["version"],
            tuple(data["runtime"]["arguments"]),
            int(data["runtime"]["timeout-seconds"]),
            int(data["runs"]["per-arm"]),
            data["prompt"]["text"],
            {
                requirement: frozenset(entry["tests"])
                for requirement, entry in data["ground-truth"].items()
            },
            arms,
        )
    except KeyError as error:
        raise MeasurementError(f"{path}: the record has no key {error}") from error


def digest(data: bytes) -> str:
    """Return the SHA-256 of ``data`` in hexadecimal."""
    return hashlib.sha256(data).hexdigest()


def files_under(directory: Path) -> Iterator[Path]:
    """Yield the files under ``directory`` in path order, outside any ``.git`` directory."""
    for path in sorted(directory.rglob("*")):
        if path.is_file() and ".git" not in path.relative_to(directory).parts:
            yield path


def trace_headers() -> set[str]:
    """Return the header line of every table under a ``trace`` directory of the dataset."""
    return {
        path.read_text(encoding="utf-8").partition("\n")[0] for path in DATA.rglob("trace/*.csv")
    }


def leaks(directory: Path) -> list[str]:
    """Return how the files under ``directory`` could carry a requirement-to-test link that
    the measurement withholds, one entry per finding; an empty list when none does.

    A finding is a path under a ``trace`` directory, a ``REQUIREMENT(`` or
    ``COMMENT(`` call, the header of a trace table of the dataset, or a test
    that a traceability report traces by its tag.
    """
    headers = trace_headers()
    found = []
    for path in files_under(directory):
        name = path.relative_to(directory).as_posix()
        if "trace" in path.relative_to(directory).parts:
            found.append(f"{name}: a trace table")
        text = path.read_bytes().decode("utf-8", "replace")
        if STRIPPED_CALL.search(text):
            found.append(f"{name}: a REQUIREMENT or COMMENT call")
        if any(line.strip() in headers for line in text.splitlines()):
            found.append(f"{name}: the header of a trace table")
        if TRACED_BY_TAG in text:
            found.append(f"{name}: a test traced by its tag")
    return found


def tracked_files(commit: str, prefix: str) -> list[str]:
    """Return the paths of the files under ``prefix`` at ``commit``, in path order."""
    listed = git("ls-tree", "-r", "-z", "--name-only", commit, "--", prefix)
    return sorted(name for name in listed.split("\0") if name)


def file_at(commit: str, path: str) -> bytes:
    """Return the contents of ``path`` at ``commit``.

    Raises:
        MeasurementError: The file is not at that commit.
    """
    completed = subprocess.run(
        ["git", "cat-file", "blob", f"{commit}:{path}"], cwd=ROOT, capture_output=True, check=False
    )
    if completed.returncode:
        raise MeasurementError(f"{path} is not at {commit}")
    return completed.stdout


def excluded_from_c(path: str) -> bool:
    """Return whether arm C does not receive ``path``, relative to the dataset."""
    if "trace" in path.split("/")[:-1]:
        return True
    return any(
        path.startswith(excluded) if excluded.endswith("/") else path == excluded
        for excluded in C_EXCLUDED
    )


def assemble_b(target: Path, commit: str) -> None:
    """Write arm B's inputs: F Prime's design document for ComQueue and the stripped source."""
    sdd = "Svc/ComQueue/docs/sdd.md"
    (target / sdd).parent.mkdir(parents=True, exist_ok=True)
    (target / sdd).write_bytes(file_at(commit, f"data/fprime-comccsds/source/{sdd}"))
    write_stripped(target)


def assemble_c(target: Path, commit: str) -> None:
    """Write arm C's inputs: the dataset without the excluded paths, and the stripped source
    at its path in the dataset.
    """
    prefix = "data/fprime-comccsds/"
    for path in tracked_files(commit, prefix):
        relative = path.removeprefix(prefix)
        if excluded_from_c(relative):
            continue
        (target / relative).parent.mkdir(parents=True, exist_ok=True)
        (target / relative).write_bytes(file_at(commit, path))
    write_stripped(target / "source")


def recorded_tags(commit: str) -> dict[str, str]:
    """Return the commit of each tag the F Prime configuration at ``commit`` records."""
    configuration = tomllib.loads(file_at(commit, CONFIGURATION).decode("utf-8"))
    return {name: entry["commit"] for name, entry in configuration.get("tag", {}).items()}


def recorded_branches(commit: str) -> list[str]:
    """Return the branches the F Prime configuration at ``commit`` records."""
    configuration = tomllib.loads(file_at(commit, CONFIGURATION).decode("utf-8"))
    return sorted(configuration.get("branch", {}))


def library_directory(library: Path | None) -> Path:
    """Return the standard library directory ``library`` or ``$WEFT_SYSML_LIBRARY`` names.

    Raises:
        MeasurementError: Neither names a directory.
    """
    named = library or (
        Path(os.environ[LIBRARY_VARIABLE]) if LIBRARY_VARIABLE in os.environ else None
    )
    if named is None or not named.is_dir():
        raise MeasurementError(f"give --library or set {LIBRARY_VARIABLE} to a directory")
    return named.resolve()


def weft_environment() -> dict[str, str]:
    """Return the environment a ``weft`` subprocess runs in, with this checkout's package first."""
    environment = dict(os.environ)
    paths = [str(ROOT / "src"), *filter(None, [environment.get("PYTHONPATH")])]
    environment["PYTHONPATH"] = os.pathsep.join(paths)
    return environment


def gap_report(commit: str, ref: str, library: Path) -> str:
    """Return ``weft report`` of ``ref`` in Markdown, derived from a clone of the repository at
    ``commit`` in which every branch and tag the F Prime configuration records is created.

    Raises:
        MeasurementError: A git step or the report fails.
    """
    with tempfile.TemporaryDirectory() as directory:
        clone = Path(directory) / "clone"
        git("clone", "-q", "--shared", "--no-checkout", str(ROOT), str(clone))
        git("checkout", "-q", "--detach", commit, cwd=clone)
        for branch in recorded_branches(commit):
            git("branch", "-f", branch, commit, cwd=clone)
        for tag, tagged in recorded_tags(commit).items():
            git("tag", "-f", tag, tagged, cwd=clone)
        completed = subprocess.run(
            [
                sys.executable,
                "-m",
                "weft.cli",
                "report",
                ref,
                "--configuration",
                CONFIGURATION,
                "--sources",
                MODEL_SOURCES,
                "--profile",
                "--library",
                str(library),
            ],
            cwd=clone,
            env=weft_environment(),
            capture_output=True,
            text=True,
            check=False,
        )
    if completed.returncode:
        raise MeasurementError(f"weft report {ref}: {completed.stderr.strip()}")
    return completed.stdout


def assemble_model(target: Path, commit: str) -> None:
    """Write the model sources and the configuration at ``commit`` into a new git repository at
    ``target``, tracked in its index, which the Weft MCP service serves.
    """
    for path in tracked_files(commit, MODEL_DIRECTORY):
        if path.endswith(".sysml") or path == CONFIGURATION:
            (target / path).parent.mkdir(parents=True, exist_ok=True)
            (target / path).write_bytes(file_at(commit, path))
    git("init", "-q", cwd=target)
    git("add", "-A", cwd=target)


def assemble_a(target: Path, arm: Arm, commit: str, library: Path, gap: bool) -> dict[str, str]:
    """Write arm A's inputs: the documents its prompt carries and the measurement ref's model.

    Returns:
        The ref arm A reads and its commit.

    Raises:
        MeasurementError: The arm names no ref, or the configuration records no such tag.
    """
    if arm.ref is None:
        raise MeasurementError(f"the arm {arm.name} names no ref")
    tags = recorded_tags(commit)
    if arm.ref not in tags:
        raise MeasurementError(f"{CONFIGURATION} at {commit} records no tag {arm.ref}")
    (target / WORKDIR).mkdir(parents=True)
    documents = target / DOCUMENTS
    if gap:
        write_text(documents / GAP_REPORT, gap_report(commit, arm.ref, library))
    write_stripped(documents)
    assemble_model(target / MODEL, tags[arm.ref])
    return {"ref": arm.ref, "commit": tags[arm.ref]}


def assemble(
    inputs: Path, record: Record, arms: Sequence[str], library: Path | None
) -> dict[str, Any]:
    """Assemble each arm's inputs under ``inputs`` from the repository's ``HEAD`` and write the
    manifest, which records the commit and the SHA-256 of every input file.

    Raises:
        MeasurementError: ``inputs`` is inside the repository or not empty, an
            arm is not ready, or an arm's inputs leak a link.
    """
    inputs = outside_repository(inputs, "inputs")
    if inputs.exists() and any(inputs.iterdir()):
        raise MeasurementError(f"the inputs directory {inputs} is not empty")
    commit = git("rev-parse", "HEAD").strip()
    manifest: dict[str, Any] = {"commit": commit, "arms": {}}
    for name in arms:
        arm = record.arm(name)
        if not arm.ready:
            raise MeasurementError(f"the arm {name} is not ready in {record.path.name}")
        target = inputs / name
        entry: dict[str, Any] = {}
        if name == "B":
            assemble_b(target / WORKDIR, commit)
        elif name == "C":
            assemble_c(target / WORKDIR, commit)
        else:
            entry.update(
                assemble_a(target, arm, commit, library_directory(library), name == "A-gap")
            )
        found = leaks(target)
        if found:
            raise MeasurementError(f"the inputs of arm {name} leak links: {found}")
        entry["files"] = {
            path.relative_to(target).as_posix(): digest(path.read_bytes())
            for path in files_under(target)
        }
        manifest["arms"][name] = entry
    write_text(inputs / MANIFEST, json.dumps(manifest, indent=2) + "\n")
    return manifest


def documents_text(documents: Path) -> str:
    """Return the documents under ``documents`` as the prompt carries them, the gap report first."""
    paths = sorted(
        files_under(documents), key=lambda path: (path.name != GAP_REPORT, path.as_posix())
    )
    return "\n\n".join(
        f'<document path="{path.relative_to(documents).as_posix()}">\n'
        f"{path.read_text(encoding='utf-8').rstrip()}\n</document>"
        for path in paths
    )


def prompt(record: Record, arm: Arm, inputs: Path) -> str:
    """Return the prompt of ``arm``: the record's text with the arm's inputs in place."""
    described = arm.inputs
    documents = inputs / arm.name / DOCUMENTS
    if documents.is_dir():
        described = f"{described}\n\n{documents_text(documents)}"
    return record.prompt.replace("{inputs}", described)


def mcp_configuration(inputs: Path, library: Path) -> dict[str, Any]:
    """Return the Claude Code MCP configuration that serves ``weft mcp`` on arm A's model."""
    model = inputs / MODEL
    environment = {"PYTHONPATH": weft_environment()["PYTHONPATH"]}
    if "SYSMLV2_CACHE_DIR" in os.environ:
        environment["SYSMLV2_CACHE_DIR"] = os.environ["SYSMLV2_CACHE_DIR"]
    return {
        "mcpServers": {
            "weft": {
                "type": "stdio",
                "command": sys.executable,
                "args": [
                    "-m",
                    "weft.cli",
                    "mcp",
                    "--root",
                    str(model),
                    "--configuration",
                    str(model / CONFIGURATION),
                    "--sources",
                    MODEL_SOURCES,
                    "--profile",
                    "--library",
                    str(library),
                ],
                "env": environment,
            }
        }
    }


def command(record: Record, arm: Arm, claude: str, mcp_file: Path | None) -> list[str]:
    """Return the Claude Code command line of one run of ``arm``; the prompt goes on standard
    input, because a list option such as ``--tools`` would take a prompt argument as a value.
    """
    argv = [claude, *record.arguments, "--model", record.model, "--tools", ",".join(arm.tools)]
    if mcp_file is not None:
        argv += ["--mcp-config", str(mcp_file)]
    if arm.allowed:
        argv += ["--allowedTools", ",".join(arm.allowed)]
    if arm.disallowed:
        argv += ["--disallowedTools", ",".join(arm.disallowed)]
    return argv


def instruction_files(directory: Path) -> list[Path]:
    """Return the agent instruction files Claude Code would read for a session in ``directory``:
    those in it and in each directory above it.
    """
    return [
        parent / name
        for parent in (directory, *directory.parents)
        for name in AGENT_INSTRUCTIONS
        if (parent / name).is_file()
    ]


def committed_record(record: Record) -> str:
    """Return the commit that last changed the record file.

    Raises:
        MeasurementError: The record is not committed, or it differs from that commit.
    """
    directory = record.path.parent
    if git("status", "--porcelain", "--", record.path.name, cwd=directory).strip():
        raise MeasurementError(f"{record.path} differs from its last commit; commit it first")
    last = git("log", "-1", "--format=%H", "--", record.path.name, cwd=directory).strip()
    if not last:
        raise MeasurementError(f"{record.path} is not committed")
    return last


def context(usage: Mapping[str, Any]) -> int:
    """Return the input tokens of one request's usage, cached or not."""
    return sum(
        int(usage.get(key) or 0)
        for key in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
    )


@dataclass
class Transcript:
    """What a run's ``stream-json`` transcript states."""

    init: dict[str, Any] | None = None
    result: dict[str, Any] | None = None
    requests: dict[str, dict[str, int]] = field(default_factory=dict)
    """The usage of each model request, by message id."""
    tool_calls: dict[str, str] = field(default_factory=dict)
    """The tool each call used, by tool use id."""
    malformed: int = 0

    @property
    def peak_context(self) -> int:
        """The input tokens of the largest request: its context."""
        return max((context(usage) for usage in self.requests.values()), default=0)

    @property
    def tools_used(self) -> dict[str, int]:
        """The number of calls of each tool."""
        return dict(sorted(Counter(self.tool_calls.values()).items()))


def read_transcript(lines: Iterable[str]) -> Transcript:
    """Read a Claude Code ``--output-format stream-json`` transcript."""
    transcript = Transcript()
    for line in lines:
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            transcript.malformed += 1
            continue
        kind = event.get("type")
        if kind == "system" and event.get("subtype") == "init":
            transcript.init = event
        elif kind == "result":
            transcript.result = event
        elif kind == "assistant" and isinstance(event.get("message"), dict):
            message = event["message"]
            if isinstance(message.get("usage"), dict):
                transcript.requests[message.get("id", "")] = message["usage"]
            for block in message.get("content") or ():
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    transcript.tool_calls[block["id"]] = block["name"]
    return transcript


def start_problems(transcript: Transcript, record: Record, arm: Arm) -> list[str]:
    """Return how the session a transcript starts differs from what the record fixes."""
    init = transcript.init
    if init is None:
        return ["the transcript holds no init event"]
    problems = []
    if init.get("model") != record.model:
        problems.append(f"the model is {init.get('model')!r}, not {record.model!r}")
    if init.get("claude_code_version") != record.version:
        problems.append(
            f"Claude Code is {init.get('claude_code_version')!r}, not {record.version!r}"
        )
    if init.get("apiKeySource") != KEY_VARIABLE:
        problems.append(f"the API key comes from {init.get('apiKeySource')!r}")
    offered = set(init.get("tools") or ())
    if offered != arm.offered:
        problems.append(f"the tools offered are {sorted(offered)}, not {sorted(arm.offered)}")
    servers = {server.get("name"): server.get("status") for server in init.get("mcp_servers", [])}
    expected = {"weft": "connected"} if arm.mcp else {}
    if servers != expected:
        problems.append(f"the MCP servers are {servers}, not {expected}")
    return problems


def answer(result: Mapping[str, Any] | None) -> dict[str, list[str]] | None:
    """Return the proposed tests of each requirement from the last JSON block of the final
    message, or ``None`` when it holds no such object.
    """
    if result is None or not isinstance(result.get("result"), str):
        return None
    blocks = JSON_BLOCK.findall(result["result"])
    if not blocks:
        return None
    try:
        data = json.loads(blocks[-1])
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict):
        return None
    proposed = {}
    for requirement, tests in data.items():
        if REQUIREMENT_ID.fullmatch(str(requirement)) and isinstance(tests, list):
            proposed[str(requirement)] = sorted({str(test).strip() for test in tests})
    return proposed


def summary(transcript: Transcript) -> dict[str, Any]:
    """Return a run's proposed links, context consumed, and tool calls."""
    result = transcript.result or {}
    usage = result.get("usage") or {}
    return {
        "answer": answer(transcript.result),
        "result": {
            "subtype": result.get("subtype"),
            "is_error": result.get("is_error"),
            "num_turns": result.get("num_turns"),
            "duration_ms": result.get("duration_ms"),
            "total_cost_usd": result.get("total_cost_usd"),
        },
        "context": {
            "peak_tokens": transcript.peak_context,
            "requests": len(transcript.requests),
            "input_tokens": context(usage),
            "output_tokens": int(usage.get("output_tokens") or 0),
        },
        "tool_calls": {"total": len(transcript.tool_calls), "by_tool": transcript.tools_used},
        "malformed_lines": transcript.malformed,
    }


def completed(run: Path) -> bool:
    """Return whether ``run`` holds a run that finished with an answer the runner recorded."""
    data = run / RUN
    return data.is_file() and json.loads(data.read_text(encoding="utf-8")).get("status") == "done"


def set_aside(run: Path) -> Path:
    """Rename the directory of a run that did not complete and return its new path."""
    attempt = 1
    while run.with_name(f"{run.name}.failed-{attempt}").exists():
        attempt += 1
    return run.rename(run.with_name(f"{run.name}.failed-{attempt}"))


def run_once(
    record: Record,
    arm: Arm,
    inputs: Path,
    run: Path,
    claude: str,
    library: Path | None,
    provenance: Mapping[str, str],
) -> dict[str, Any]:
    """Run ``arm`` once into the directory ``run`` and return what ``run.json`` records.

    The session's home directory is a new directory under ``run``, removed
    after the session, so no user setting, instruction file, or memory of the
    person running the measurement reaches it.
    """
    run.mkdir(parents=True)
    home = run / HOME
    home.mkdir()
    mcp_file = None
    if arm.mcp:
        mcp_file = run / "mcp.json"
        configuration = mcp_configuration(inputs / arm.name, library_directory(library))
        write_text(mcp_file, json.dumps(configuration, indent=2) + "\n")
    argv = command(record, arm, claude, mcp_file)
    text = prompt(record, arm, inputs)
    write_text(run / "prompt.txt", text)
    environment = dict(os.environ)
    environment["HOME"] = str(home)
    environment["CLAUDE_CONFIG_DIR"] = str(home / ".claude")
    started = datetime.now(UTC).isoformat(timespec="seconds")
    try:
        with (run / STREAM).open("wb") as stream, (run / "stderr.txt").open("wb") as errors:
            exit_code: int | None = subprocess.run(
                argv,
                input=text.encode("utf-8"),
                stdout=stream,
                stderr=errors,
                cwd=inputs / arm.name / WORKDIR,
                env=environment,
                timeout=record.timeout,
                check=False,
            ).returncode
    except subprocess.TimeoutExpired:
        exit_code = None
    finally:
        shutil.rmtree(home)
    finished = datetime.now(UTC).isoformat(timespec="seconds")
    with (run / STREAM).open(encoding="utf-8", errors="replace") as stream:
        transcript = read_transcript(stream)
    problems = start_problems(transcript, record, arm)
    if exit_code is None:
        problems.append(f"the session exceeded {record.timeout} seconds")
    elif exit_code:
        problems.append(f"Claude Code exited with status {exit_code}")
    data = {
        "arm": arm.name,
        "run": run.name,
        "status": "done" if not problems else "failed",
        "problems": problems,
        "started": started,
        "finished": finished,
        "command": [*argv[1:]],
        **provenance,
        **summary(transcript),
    }
    write_text(run / RUN, json.dumps(data, indent=2) + "\n")
    return data


def run_arms(
    inputs: Path,
    transcripts: Path,
    record: Record,
    arms: Sequence[str],
    runs: int | None,
    claude: str,
    library: Path | None,
) -> list[dict[str, Any]]:
    """Run each arm until it has the record's number of completed runs.

    A run that already completed is kept. A run that did not complete is set
    aside as ``run-NN.failed-K`` and the runner stops, so the cause is read
    before another run is spent.

    Raises:
        MeasurementError: A directory is inside the repository, the API key is
            not set, the record is not committed or not fixed, Claude Code is
            not the recorded version, the inputs are not the manifest's, an
            instruction file would reach a session, or a run fails.
    """
    inputs = outside_repository(inputs, "inputs")
    transcripts = outside_repository(transcripts, "transcripts")
    if not os.environ.get(KEY_VARIABLE):
        raise MeasurementError(f"set {KEY_VARIABLE}; the runner reads the key from it only")
    if record.status != "fixed":
        raise MeasurementError(f"{record.path.name} has status {record.status!r}, not 'fixed'")
    record_commit = committed_record(record)
    version = subprocess.run(
        [claude, "--version"], capture_output=True, text=True, check=False
    ).stdout.split()
    if not version or version[0] != record.version:
        raise MeasurementError(f"{claude} --version gives {version}, not {record.version}")
    manifest = json.loads((inputs / MANIFEST).read_text(encoding="utf-8"))
    provenance = {
        "model": record.model,
        "claude_code": record.version,
        "record": record.path.name,
        "record_commit": record_commit,
        "inputs_commit": manifest["commit"],
    }
    done = []
    for name in arms:
        arm = record.arm(name)
        if not arm.ready:
            raise MeasurementError(f"the arm {name} is not ready in {record.path.name}")
        if name not in manifest["arms"]:
            raise MeasurementError(f"the inputs hold no arm {name}; assemble them first")
        for path, expected in manifest["arms"][name]["files"].items():
            if digest((inputs / name / path).read_bytes()) != expected:
                raise MeasurementError(f"{name}/{path} differs from the manifest")
        workdir = inputs / name / WORKDIR
        if instruction_files(workdir):
            raise MeasurementError(
                f"instruction files would reach the session: {instruction_files(workdir)}"
            )
        for index in range(1, (runs or record.runs) + 1):
            run = transcripts / name / f"run-{index:02d}"
            if completed(run):
                continue
            if run.exists():
                set_aside(run)
            data = run_once(record, arm, inputs, run, claude, library, provenance)
            if data["status"] != "done":
                set_aside(run)
                raise MeasurementError(f"{name} {run.name} failed: {data['problems']}")
            done.append(data)
            print(f"{name} {run.name}: {data['tool_calls']['total']} tool calls")
    return done


def ground_truth_links(record: Record) -> list[tuple[str, str]]:
    """Return the ground-truth links in requirement and test order."""
    return sorted(record.links)


def score_run(data: Mapping[str, Any], record: Record) -> dict[str, Any]:
    """Score one run's proposed links against the ground truth.

    Recall counts the ground-truth links the run proposed. A link the run
    proposed for a scored requirement that is not in the ground truth is
    listed for review; a test outside the 31 declared tests is listed too.
    A run whose final message holds no answer has recall 0.
    """
    proposed = data.get("answer") or {}
    links = {
        (requirement, test)
        for requirement, tests in proposed.items()
        if requirement in record.ground_truth
        for test in tests
    }
    names = set(test_names(stripped_sources()[TEST_MAIN]))
    found = sorted(links & record.links)
    return {
        "run": data["run"],
        "answered": data.get("answer") is not None,
        "recall": len(found) / len(record.links),
        "found": [list(link) for link in found],
        "missed": [list(link) for link in sorted(record.links - links)],
        "outside": [list(link) for link in sorted(links - record.links)],
        "undeclared": sorted({test for _, test in links if test not in names}),
        "context": data["context"],
        "tool_calls": data["tool_calls"],
        "total_cost_usd": data["result"].get("total_cost_usd"),
    }


def read_review(path: Path | None) -> dict[tuple[str, str], str]:
    """Return the verdict of each reviewed link, ``confirmed`` or ``unconfirmed``.

    Raises:
        MeasurementError: A verdict is neither.
    """
    if path is None or not path.is_file():
        return {}
    with path.open("rb") as file:
        entries = tomllib.load(file).get("link", [])
    verdicts = {}
    for entry in entries:
        if entry["verdict"] not in ("confirmed", "unconfirmed"):
            raise MeasurementError(f"{path}: the verdict {entry['verdict']!r} is not allowed")
        verdicts[(entry["requirement"], entry["test"])] = entry["verdict"]
    return verdicts


def score(transcripts: Path, record: Record, review: Path | None = None) -> dict[str, Any]:
    """Score every completed run under ``transcripts`` and return the results.

    Raises:
        MeasurementError: The runs were made under another record commit than
            each other.
    """
    verdicts = read_review(review)
    arms: dict[str, Any] = {}
    commits = set()
    for arm in sorted(path for path in transcripts.iterdir() if path.is_dir()):
        runs = sorted(path for path in arm.glob("run-*") if completed(path))
        failed = sorted(path.name for path in arm.glob("run-*.failed-*"))
        if not runs:
            continue
        scored = []
        for run in runs:
            data = json.loads((run / RUN).read_text(encoding="utf-8"))
            commits.add(data["record_commit"])
            scored.append(score_run(data, record))
        outside = Counter(tuple(link) for entry in scored for link in entry["outside"])
        recalls = [entry["recall"] for entry in scored]
        arms[arm.name] = {
            "runs": scored,
            "failed_runs": failed,
            "recall": {"mean": mean(recalls), "min": min(recalls), "max": max(recalls)},
            "outside": [
                {
                    "requirement": requirement,
                    "test": test,
                    "runs": count,
                    "review": verdicts.get((requirement, test), "pending"),
                }
                for (requirement, test), count in sorted(outside.items())
            ],
            "peak_context_mean": mean(entry["context"]["peak_tokens"] for entry in scored),
            "tool_calls_mean": mean(entry["tool_calls"]["total"] for entry in scored),
        }
    if len(commits) > 1:
        raise MeasurementError(f"the runs were made under several record commits: {commits}")
    return {
        "record_commit": commits.pop() if commits else None,
        "ground_truth": [list(link) for link in ground_truth_links(record)],
        "arms": arms,
    }


def results_table(results: Mapping[str, Any]) -> str:
    """Return the per-arm figures of ``results`` as a Markdown table."""
    rows = [
        "| Arm | Runs | Recall (mean, min, max) | Links outside the ground truth "
        "(confirmed, unconfirmed, pending) | Peak context (mean tokens) | Tool calls (mean) |",
        "|---|---|---|---|---|---|",
    ]
    for name, arm in results["arms"].items():
        reviews = Counter(entry["review"] for entry in arm["outside"])
        recall = arm["recall"]
        rows.append(
            f"| {name} | {len(arm['runs'])} | {recall['mean']:.3f}, {recall['min']:.3f}, "
            f"{recall['max']:.3f} | {len(arm['outside'])} ({reviews['confirmed']}, "
            f"{reviews['unconfirmed']}, {reviews['pending']}) | "
            f"{arm['peak_context_mean']:.0f} | {arm['tool_calls_mean']:.1f} |"
        )
    return "\n".join(rows) + "\n"


def pack(transcripts: Path, archive: Path) -> str:
    """Write every file under ``transcripts`` into the gzipped tar ``archive`` and return its
    SHA-256.

    Raises:
        MeasurementError: A path is inside the repository, a session's home
            directory is left, or a file holds the value of ``ANTHROPIC_API_KEY``.
    """
    transcripts = outside_repository(transcripts, "transcripts")
    archive = outside_repository(archive, "archive")
    key = os.environ.get(KEY_VARIABLE, "").encode("utf-8")
    files = list(files_under(transcripts))
    for path in files:
        if HOME in path.relative_to(transcripts).parts:
            raise MeasurementError(f"{path} is in a session's home directory")
        if key and key in path.read_bytes():
            raise MeasurementError(f"{path} holds the API key")
    with tarfile.open(archive, "w:gz") as packed:
        for path in files:
            packed.add(path, arcname=f"{transcripts.name}/{path.relative_to(transcripts)}")
    return digest(archive.read_bytes())


def run_strip(arguments: argparse.Namespace) -> None:
    """Write the stripped test source under ``arguments.out`` and print each file."""
    for written in write_stripped(arguments.out):
        print(written)


def run_inventory(arguments: argparse.Namespace) -> None:
    """Rewrite the test inventory derived from the stripped source and print its path."""
    write_text(STRIPPED_INVENTORY, inventory_table(stripped_sources()[TEST_MAIN]))
    print(STRIPPED_INVENTORY.relative_to(ROOT).as_posix())


def run_inputs(arguments: argparse.Namespace) -> None:
    """Assemble the arms' inputs and print the manifest's commit."""
    record = read_record(arguments.record)
    arms = arguments.arm or [name for name in ARMS if record.arm(name).ready]
    manifest = assemble(arguments.inputs, record, arms, arguments.library)
    print(f"inputs of {', '.join(manifest['arms'])} at {manifest['commit']}")


def run_run(arguments: argparse.Namespace) -> None:
    """Run the arms."""
    record = read_record(arguments.record)
    arms = arguments.arm or [name for name in ARMS if record.arm(name).ready]
    run_arms(
        arguments.inputs,
        arguments.transcripts,
        record,
        arms,
        arguments.runs,
        arguments.claude,
        arguments.library,
    )


def run_score(arguments: argparse.Namespace) -> None:
    """Score the runs, write the results, and print the per-arm table."""
    record = read_record(arguments.record)
    results = score(arguments.transcripts, record, arguments.review)
    if arguments.out is not None:
        write_text(arguments.out, json.dumps(results, indent=2) + "\n")
    print(results_table(results), end="")


def run_pack(arguments: argparse.Namespace) -> None:
    """Pack the transcripts and print the archive's SHA-256."""
    print(pack(arguments.transcripts, arguments.archive))


def parser() -> argparse.ArgumentParser:
    """Return the parser of the script's arguments."""
    command = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = command.add_subparsers(dest="command", required=True)
    stripping = commands.add_parser("strip", help="write the stripped test source")
    stripping.add_argument("out", type=Path)
    stripping.set_defaults(run=run_strip)
    commands.add_parser(
        "inventory", help="rewrite the test inventory derived from the stripped source"
    ).set_defaults(run=run_inventory)
    assembling = commands.add_parser("inputs", help="assemble each arm's inputs")
    assembling.add_argument("inputs", type=Path)
    running = commands.add_parser("run", help="run each arm with Claude Code in headless mode")
    running.add_argument("inputs", type=Path)
    running.add_argument("transcripts", type=Path)
    running.add_argument("--runs", type=int, help="runs per arm (default: the record's)")
    running.add_argument("--claude", default="claude", help="the Claude Code program")
    for subcommand in (assembling, running):
        subcommand.add_argument("--arm", action="append", choices=ARMS)
        subcommand.add_argument("--library", type=Path, help=f"default: ${LIBRARY_VARIABLE}")
    assembling.set_defaults(run=run_inputs)
    running.set_defaults(run=run_run)
    scoring = commands.add_parser("score", help="score the runs against the ground truth")
    scoring.add_argument("transcripts", type=Path)
    scoring.add_argument("--out", type=Path, help="the results file to write")
    scoring.add_argument("--review", type=Path, default=REVIEW)
    scoring.set_defaults(run=run_score)
    for subcommand in (assembling, running, scoring):
        subcommand.add_argument("--record", type=Path, default=RECORD)
    packing = commands.add_parser("pack", help="pack the transcripts into one archive")
    packing.add_argument("transcripts", type=Path)
    packing.add_argument("archive", type=Path)
    packing.set_defaults(run=run_pack)
    return command


def main(argv: list[str] | None = None) -> int:
    """Run the script; return 0, or 1 with the error on standard error."""
    arguments = parser().parse_args(argv)
    try:
        arguments.run(arguments)
    except (MeasurementError, OSError) as error:
        print(f"measurement: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
