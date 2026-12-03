import ast
import re

import weft
from weft.test._checkout import ROOT, needs_checkout

pytestmark = needs_checkout

SPEC = ROOT / "docs" / "SPEC.md"


def spec_text():
    return SPEC.read_text(encoding="utf-8")


def test_spec_version_is_the_package_version():
    version = re.search(r"^version: (\S+)$", spec_text(), re.MULTILINE)
    assert version is not None
    assert version.group(1) == weft.__version__


def test_every_verified_by_names_an_existing_test():
    references = re.findall(r"^\s+- verifiedBy: (\S+)$", spec_text(), re.MULTILINE)
    assert references
    for reference in references:
        path, _, name = reference.partition("::")
        module = ROOT / path
        assert module.is_file(), reference
        tree = ast.parse(module.read_text(encoding="utf-8"))
        functions = {node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)}
        assert name in functions, reference


def test_an_item_with_a_test_is_at_least_implemented():
    for item in re.split(r"\n(?=- R\d)", spec_text()):
        if "- verifiedBy:" in item:
            assert re.search(r"- implementation: (implemented|verified)", item), item[:40]
