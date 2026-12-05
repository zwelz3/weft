import re
import tomllib

import weft
from weft.test._checkout import ROOT, needs_checkout

RELEASE_HEADING = re.compile(r"^## \[(?P<version>[^\]]+)\]", re.MULTILINE)
VERSION_BEFORE_THE_FIRST_RELEASE = "0.0.3"


def test_package_imports_and_has_a_pep440_version():
    assert re.fullmatch(r"\d+\.\d+\.\d+(\.dev\d+)?", weft.__version__)


@needs_checkout
def test_pytest_puts_src_on_path():
    # A bare checkout runs the suite without `pip install -e .`, so the
    # src layout must be on pytest's path or `import weft` fails at collection.
    config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert "src" in config["tool"]["pytest"]["ini_options"]["pythonpath"]


def newest_released_version(changelog: str) -> str | None:
    for heading in RELEASE_HEADING.finditer(changelog):
        if heading["version"] != "Unreleased":
            return heading["version"]
    return None


def test_the_newest_released_heading_is_the_first_below_unreleased():
    changelog = "## [Unreleased]\n\n## [0.1.0] - 2027-01-04\n\n## [0.0.9] - 2026-12-20\n"
    assert newest_released_version(changelog) == "0.1.0"
    assert newest_released_version("# Changelog\n\n## [Unreleased]\n") is None


@needs_checkout
def test_the_version_is_the_newest_released_changelog_heading():
    released = newest_released_version((ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))
    if released is None:
        assert weft.__version__ == VERSION_BEFORE_THE_FIRST_RELEASE, (
            f"__version__ is {weft.__version__}, and CHANGELOG.md has no released heading, "
            f"so the version stays {VERSION_BEFORE_THE_FIRST_RELEASE} until the release commit "
            "that adds the first release entry (AGENTS.md rule 16)"
        )
    else:
        assert weft.__version__ == released, (
            f"__version__ is {weft.__version__}, and the newest released heading of "
            f"CHANGELOG.md is {released}; the version changes only in the release commit "
            "that adds its entry (AGENTS.md rule 16)"
        )
