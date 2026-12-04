"""Regression fence for issue #13.

Applies the committed Kotar edits in edits/ to model/ and checks what the spike record reports.
Needs git; the strict check also needs the toolkit CLI (SYSMLV2_BIN) and the standard library
(WEFT_SYSML_LIBRARY). Run directly:

    python -m pytest -o addopts="" spike/kotar/test_kotar.py
"""

import collections
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

HERE = Path(__file__).parent
EDITS = sorted((HERE / "edits").glob("*.diff"))
LINES_CHANGED = {
    "1-add-part": (1, 0),
    "2-rename": (4, 4),
    "3-move": (3, 3),
    "4-satisfy": (1, 0),
}
EDITED_ELEMENT = {
    "2-rename": ("Plant::Components::Pump", "Plant::Components::CentrifugalPump"),
    "3-move": ("Plant::Components::BootLoader", "Plant::Interfaces::BootLoader"),
}


def model_text(directory):
    return "\n".join(p.read_text(encoding="utf-8") for p in sorted(directory.glob("*.sysml")))


def preserved(text):
    return {
        "short names": collections.Counter(re.findall(r"<'([^']+)'>", text)),
        "metadata usages": collections.Counter(re.findall(r"[@#]\w+", text)),
        "line comments": collections.Counter(re.findall(r"//[^\n]*", text)),
        "block comments": collections.Counter(re.findall(r"/\*.*?\*/", text, re.S)),
    }


@pytest.fixture(scope="module")
def states(tmp_path_factory):
    if shutil.which("git") is None:
        pytest.skip("git is not on PATH")
    work = tmp_path_factory.mktemp("kotar")
    shutil.copytree(HERE / "model", work / "0-original")
    result = {"0-original": work / "0-original"}
    previous = work / "0-original"
    for diff in EDITS:
        state = work / diff.stem
        shutil.copytree(previous, state)
        subprocess.run(["git", "apply", str(diff)], cwd=state, check=True)
        result[diff.stem] = previous = state
    return result


def test_each_edit_changes_only_the_lines_of_the_edited_element():
    for diff in EDITS:
        lines = diff.read_text(encoding="utf-8").splitlines()
        added = sum(1 for line in lines if line.startswith("+") and not line.startswith("+++"))
        removed = sum(1 for line in lines if line.startswith("-") and not line.startswith("---"))
        assert (added, removed) == LINES_CHANGED[diff.stem], diff.name


def test_short_names_metadata_and_comments_survive_every_edit(states):
    original = preserved(model_text(states["0-original"]))
    for name, directory in states.items():
        assert preserved(model_text(directory)) == original, name


def test_the_rename_updates_every_reference_in_both_files(states):
    before = model_text(states["1-add-part"])
    after = model_text(states["2-rename"])
    assert len(re.findall(r"(?:: |> )Pump\b", before)) == 4
    assert not re.search(r"(?:: |> )Pump\b", after)
    assert len(re.findall(r"(?:: |> )CentrifugalPump\b", after)) == 4


def identity_record():
    return json.loads((HERE / "identity.json").read_text(encoding="utf-8"))


def owning_membership(element):
    return f"OwningMembership at {element.rsplit('::', 1)[0]}"


def removed_outside_the_edited_element(edit):
    removed = list(edit["ids_removed"])
    if edit["edit"] not in EDITED_ELEMENT:
        return removed
    before, _ = EDITED_ELEMENT[edit["edit"]]
    if owning_membership(before) in removed:
        removed.remove(owning_membership(before))
    return [
        entry
        for entry in removed
        if not (entry.endswith(f" at {before}") or f" at {before}::" in entry)
    ]


def test_kotar_ids_change_only_at_and_under_the_renamed_or_moved_element():
    for edit in identity_record()["edits"]:
        assert removed_outside_the_edited_element(edit) == [], edit["edit"]
        assert edit["ids_kept"] == edit["elements_before"] - len(edit["ids_removed"])


def test_a_rename_or_move_replaces_the_owning_package_membership():
    for edit in identity_record()["edits"]:
        if edit["edit"] in EDITED_ELEMENT:
            before, after = EDITED_ELEMENT[edit["edit"]]
            assert edit["ids_removed"].count(owning_membership(before)) == 1, edit["edit"]
            assert edit["ids_added"].count(owning_membership(after)) == 1, edit["edit"]


def test_a_sibling_whose_name_extends_the_edited_element_is_outside_it():
    rename = next(edit for edit in identity_record()["edits"] if edit["edit"] == "2-rename")
    sibling = "FeatureTyping at Plant::Components::PumpController"
    rename["ids_removed"].append(sibling)
    assert removed_outside_the_edited_element(rename) == [sibling]


def test_added_lines_are_tab_indented_like_the_line_before_them():
    for diff in EDITS:
        previous = None
        for line in diff.read_text(encoding="utf-8").splitlines():
            if line.startswith(("diff ", "index ", "--- ", "+++ ", "@@ ")):
                previous = None
                continue
            if line.startswith("+"):
                indent = re.match(r"[ \t]*", line[1:]).group()
                assert set(indent) <= {"\t"}, (diff.name, line)
                if previous is not None and not previous.startswith("+"):
                    assert indent == re.match(r"[ \t]*", previous[1:]).group(), (diff.name, line)
            previous = line


@pytest.mark.parametrize("state", ["0-original", *(diff.stem for diff in EDITS)])
def test_each_state_passes_the_strict_check(states, state):
    binary, library = os.environ.get("SYSMLV2_BIN"), os.environ.get("WEFT_SYSML_LIBRARY")
    if not (binary and library):
        pytest.skip("SYSMLV2_BIN and WEFT_SYSML_LIBRARY are not set")
    files = sorted(str(p) for p in states[state].glob("*.sysml"))
    result = subprocess.run(
        [binary, "check", "--strict", "--lib", library, *files],
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
