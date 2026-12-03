"""The toolkit build script reports why a failing git step failed."""

import importlib.util
import subprocess
import sys

import pytest

from weft.test._checkout import ROOT, needs_checkout

pytestmark = needs_checkout


@pytest.fixture
def build_toolkit():
    spec = importlib.util.spec_from_file_location(
        "build_toolkit", ROOT / "scripts/build_toolkit.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_run_returns_standard_output(build_toolkit):
    assert build_toolkit.run(sys.executable, "-c", "print('built')") == "built"


def test_a_failing_command_exits_with_its_standard_error(build_toolkit):
    failing = "import sys; sys.stderr.write('error: no such commit'); sys.exit(3)"
    with pytest.raises(SystemExit) as exit_info:
        build_toolkit.run(sys.executable, "-c", failing)
    message = str(exit_info.value.code)
    assert "exited with status 3" in message
    assert "error: no such commit" in message


def test_a_stale_patch_is_named_with_gits_message(build_toolkit, tmp_path, monkeypatch):
    source = tmp_path / "sysml-toolkit"
    source.mkdir()
    subprocess.run(["git", "init", "-q", str(source)], check=True)
    patches = tmp_path / "toolkit" / "patches"
    patches.mkdir(parents=True)
    (patches / "0001-stale.patch").write_text(
        "--- a/absent.txt\n+++ b/absent.txt\n@@ -1 +1 @@\n-before\n+after\n", encoding="utf-8"
    )
    monkeypatch.setattr(build_toolkit, "ROOT", tmp_path)
    with pytest.raises(SystemExit) as exit_info:
        build_toolkit.apply_patches(source)
    message = str(exit_info.value.code)
    assert "0001-stale.patch" in message
    assert "absent.txt" in message
