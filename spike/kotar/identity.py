"""Build identity.json for issue #13 from the driver's API dumps.

Reads ``api-identity.json`` and the ``api-elements-*.json`` files that ``driver/identity.js``
writes to ``$KOTAR_WORK/kotar-logs``. The last five commits in ``api-identity.json`` are the
replay's original state and its four edits. Each element is labeled by its type and the names
along its owner chain. The final state's ids are compared with the toolkit CLI's ``convert --to
full-json`` output for the final state, which is the committed model with the four diffs in
edits/ applied, given to the CLI as bare file names from that state's directory. Needs git,
``SYSMLV2_BIN``, and ``WEFT_SYSML_LIBRARY``. Run:

    python spike/kotar/identity.py "$KOTAR_WORK/kotar-logs" > spike/kotar/identity.json
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
EDITS = sorted((HERE / "edits").glob("*.diff"))
SOURCE = (
    "Element ids from the in-tab SysML v2 API (GET /svc/sysmlv2/projects/{project}/commits/"
    "{commit}/elements) at the autosave commits Kotar 1.2.8-1 made during the replay of the four"
    " edits"
)


def api_states(logs):
    dump = json.loads((logs / "api-identity.json").read_text(encoding="utf-8"))
    commits = sorted(dump, key=lambda commit: commit["created"])[-(len(EDITS) + 1) :]
    states = []
    for commit in commits:
        stamp = commit["created"].replace(":", "").replace(".", "")
        path = logs / f"api-elements-{stamp}.json"
        states.append(json.loads(path.read_text(encoding="utf-8")))
    return states


def labels(elements):
    by_id = {element["@id"]: element for element in elements}

    def owner_path(element):
        names = []
        while element is not None:
            if element.get("name"):
                names.append(element["name"])
            owner = element.get("owner")
            element = by_id.get(owner["@id"]) if owner else None
        return "::".join(reversed(names))

    return {element["@id"]: f"{element['@type']} at {owner_path(element)}" for element in elements}


def cli_ids(binary, library):
    with tempfile.TemporaryDirectory() as work:
        state = Path(work) / "state"
        shutil.copytree(HERE / "model", state)
        for diff in EDITS:
            subprocess.run(["git", "apply", str(diff)], cwd=state, check=True)
        files = sorted(path.name for path in state.glob("*.sysml"))
        result = subprocess.run(
            [binary, "convert", "--to", "full-json", "--lib", library, *files],
            cwd=state,
            check=True,
            capture_output=True,
            text=True,
        )
    return {element["@id"] for element in json.loads(result.stdout)}


def main():
    states = [labels(elements) for elements in api_states(Path(sys.argv[1]))]
    edits = [
        {
            "edit": diff.stem,
            "elements_before": len(before),
            "elements_after": len(after),
            "ids_kept": len(before.keys() & after.keys()),
            "ids_removed": sorted(before[id_] for id_ in before.keys() - after.keys()),
            "ids_added": sorted(after[id_] for id_ in after.keys() - before.keys()),
        }
        for diff, before, after in zip(EDITS, states[:-1], states[1:], strict=True)
    ]
    final = states[-1].keys()
    in_cli = final & cli_ids(os.environ["SYSMLV2_BIN"], os.environ["WEFT_SYSML_LIBRARY"])
    record = {
        "source": SOURCE,
        "final_state_ids_in_pinned_cli_full_json": f"{len(in_cli)} of {len(final)}",
        "edits": edits,
    }
    sys.stdout.write(json.dumps(record, indent=1) + "\n")


if __name__ == "__main__":
    main()
