import re
import tomllib

import pytest

import weft
from weft.test._checkout import ROOT, needs_checkout

RELEASE_HEADING = re.compile(r"^## \[(?P<version>[^\]]+)\]", re.MULTILINE)


def test_package_imports_and_has_a_pep440_version():
    assert re.fullmatch(r"\d+\.\d+\.\d+(\.dev\d+)?", weft.__version__)


@needs_checkout
def test_pytest_puts_src_on_path():
    # A bare checkout runs the suite without `pip install -e .`, so the
    # src layout must be on pytest's path or `import weft` fails at collection.
    config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert "src" in config["tool"]["pytest"]["ini_options"]["pythonpath"]


@needs_checkout
def test_changelog_names_the_released_version():
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    newest = RELEASE_HEADING.search(text)
    assert newest, "CHANGELOG.md has no release heading"
    if newest["version"] == "Unreleased":
        pytest.skip("between releases")
    assert newest["version"] == weft.__version__
