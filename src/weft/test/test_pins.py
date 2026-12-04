"""The pinned commits agree wherever they are stated.

Decision 0002 pins sysml-toolkit and the standard library, decision 0003 pins
holonic, and docs/VERSIONS.md records all three. ``toolkit/pins.toml`` is the
file CI and ``scripts/build_toolkit.py`` read the toolkit pins from, and
``pyproject.toml`` and ``pixi.toml`` install holonic at its pin. The packaged
metaclass table records the toolkit commit it was generated at. Each pin is
read from its decision and compared with the other artifacts, so a change to
one without the others fails here. The check reads only the checkout
(AGENTS.md rule 9).
"""

import re
import tomllib

from weft.metamodel import load_metamodel
from weft.test._checkout import ROOT, needs_checkout

pytestmark = needs_checkout

HASH = re.compile(r"`([0-9a-f]{40})`")


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def decision_hash(rel, row_marker):
    for line in read(rel).splitlines():
        if row_marker in line:
            found = HASH.findall(line)
            if found:
                return found[0]
    raise AssertionError(f"no pinned hash on a line containing {row_marker!r} in {rel}")


def versions_row_hashes(project):
    """The hashes in the Version cell and in the review cell of a project's row."""
    for row in read("docs/VERSIONS.md").splitlines():
        if row.startswith(f"| [{project}]"):
            _, _, version, review, _ = row.split("|")
            return HASH.findall(version), HASH.findall(review)
    raise AssertionError(f"docs/VERSIONS.md has no row for {project}")


def holonic_pin():
    text = read("docs/decisions/0003-holonic-for-graph-organization.md")
    match = re.search(r"pins holonic `main` at commit `([0-9a-f]{40})`", text)
    assert match, "decision 0003 states no holonic pin"
    return match.group(1)


def test_toolkit_and_library_pins_agree():
    decision = "docs/decisions/0002-sysml-toolkit-for-parsing-and-checking.md"
    toolkit = decision_hash(decision, "| sysml-toolkit |")
    library = decision_hash(decision, "| SysML-v2-Release")
    pins = tomllib.loads(read("toolkit/pins.toml"))
    assert pins == {"toolkit": toolkit, "library": library}
    pinned, reviewed = versions_row_hashes("sysml-toolkit")
    assert pinned == [toolkit, library]
    assert {toolkit, library} <= set(reviewed)


def test_the_metaclass_table_was_generated_at_the_toolkit_pin():
    pins = tomllib.loads(read("toolkit/pins.toml"))
    assert load_metamodel().toolkit == pins["toolkit"]


def test_ci_and_the_build_script_read_the_pin_file():
    assert "toolkit/pins.toml" in read(".github/workflows/ci.yml")
    assert '"toolkit" / "pins.toml"' in read("scripts/build_toolkit.py")


def test_holonic_pin_agrees():
    pin = holonic_pin()
    versions = [
        row for row in read("docs/VERSIONS.md").splitlines() if row.startswith("| [holonic]")
    ]
    assert versions and f"pinned at `{pin}`" in versions[0]
    dependencies = tomllib.loads(read("pyproject.toml"))["project"]["dependencies"]
    assert f"holonic @ git+https://github.com/zwelz3/holonic@{pin}" in dependencies
    pixi = tomllib.loads(read("pixi.toml"))
    assert pixi["pypi-dependencies"]["holonic"] == {
        "git": "https://github.com/zwelz3/holonic",
        "rev": pin,
    }
