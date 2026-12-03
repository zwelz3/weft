"""The handoff hook is wired up, keeps the agent's notes, and fits the hook output limit."""

import json
import re
import shutil
import subprocess
import sys

from weft.test._checkout import ROOT, needs_checkout

pytestmark = needs_checkout
SCRIPT = ".claude/hooks/handoff.py"


def hook_entries(event):
    settings = json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8"))
    return settings["hooks"][event]


def commands(event):
    return [hook["command"] for entry in hook_entries(event) for hook in entry["hooks"]]


def test_hooks_run_the_script():
    assert (ROOT / SCRIPT).is_file()
    assert all(f'{SCRIPT}" precompact' in c for c in commands("PreCompact"))
    assert all(f'{SCRIPT}" sessionstart' in c for c in commands("SessionStart"))
    assert commands("PreCompact") and commands("SessionStart")


def test_a_failing_hook_never_exits_with_the_blocking_code():
    for command in commands("PreCompact") + commands("SessionStart"):
        assert command.endswith("|| exit 1")


def test_session_start_fires_after_compaction_and_clear():
    matchers = [entry["matcher"] for entry in hook_entries("SessionStart")]
    for source in ("compact", "clear"):
        assert any(re.search(m, source) for m in matchers)


def test_handoff_is_not_committed():
    ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert ".claude/handoff.md" in ignored


def run(repo, *args):
    return subprocess.run(
        [sys.executable, str(repo / SCRIPT), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    ).stdout


def sandbox(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / ".claude/hooks").mkdir(parents=True)
    shutil.copy(ROOT / SCRIPT, tmp_path / SCRIPT)
    return tmp_path


def test_notes_survive_and_state_is_rewritten(tmp_path):
    repo = sandbox(tmp_path)
    handoff = repo / ".claude/handoff.md"
    assert "Keep verbatim" in run(repo, "precompact")
    text = handoff.read_text(encoding="utf-8")
    assert "None recorded." in text
    handoff.write_text(
        text.replace("None recorded.", "Merge #99 once CI is green."), encoding="utf-8"
    )
    restored = run(repo, "sessionstart")
    assert "Merge #99 once CI is green." in restored
    rewritten = handoff.read_text(encoding="utf-8")
    assert "Merge #99 once CI is green." in rewritten
    assert rewritten.count("## Repository state") == 1
    assert "(session start)" in rewritten


def test_restored_handoff_fits_the_output_limit(tmp_path):
    repo = sandbox(tmp_path)
    run(repo, "precompact")
    handoff = repo / ".claude/handoff.md"
    long_notes = "\n".join(f"- item {n}" for n in range(3000))
    handoff.write_text(
        handoff.read_text(encoding="utf-8").replace("None recorded.", long_notes), encoding="utf-8"
    )
    restored = run(repo, "sessionstart")
    assert len(restored) <= 10_000
    assert "Shortened to fit" in restored
    assert "item 2999" in handoff.read_text(encoding="utf-8")


def test_text_outside_the_generated_block_survives(tmp_path):
    repo = sandbox(tmp_path)
    handoff = repo / ".claude/handoff.md"
    run(repo, "precompact")
    edited = handoff.read_text(encoding="utf-8").replace("## Notes", "## Next actions")
    handoff.write_text(edited + "\nAppended after the state: merge #5.\n", encoding="utf-8")
    run(repo, "sessionstart")
    rewritten = handoff.read_text(encoding="utf-8")
    assert "## Next actions" in rewritten
    assert "Appended after the state: merge #5." in rewritten
    assert rewritten.count("## Repository state") == 1
    assert "(session start)" in rewritten


def test_json_output_carries_the_handoff_as_additional_context(tmp_path):
    repo = sandbox(tmp_path)
    run(repo, "precompact")
    handoff = repo / ".claude/handoff.md"
    handoff.write_text(
        handoff.read_text(encoding="utf-8").replace("None recorded.", "Merge #7."), encoding="utf-8"
    )
    output = json.loads(run(repo, "sessionstart", "--json"))["hookSpecificOutput"]
    assert output["hookEventName"] == "SessionStart"
    assert "Merge #7." in output["additionalContext"]
    assert "(session start)" in output["additionalContext"]


def test_json_output_fits_the_output_limit_after_escaping(tmp_path):
    repo = sandbox(tmp_path)
    run(repo, "precompact")
    handoff = repo / ".claude/handoff.md"
    long_notes = "\n".join(f'- "item" {n} → done' for n in range(3000))
    handoff.write_text(
        handoff.read_text(encoding="utf-8").replace("None recorded.", long_notes), encoding="utf-8"
    )
    output = run(repo, "sessionstart", "--json").rstrip("\n")
    assert len(output) <= 9000
    assert "Shortened to fit" in json.loads(output)["hookSpecificOutput"]["additionalContext"]


def test_unknown_arguments_are_rejected(tmp_path):
    repo = sandbox(tmp_path)
    for args in (
        ["sessionstart", "--JSON"],
        ["precompact", "--json"],
        ["sessionstart", "--json", "x"],
    ):
        result = subprocess.run(
            [sys.executable, str(repo / SCRIPT), *args],
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        assert result.returncode == 1
        assert result.stdout == ""
