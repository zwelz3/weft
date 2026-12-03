from weft.test._checkout import CHECKOUT_MARKERS, find_checkout


def populate(root, files):
    for rel in files:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()


def test_a_weft_checkout_is_found_from_a_module_inside_it(tmp_path):
    populate(tmp_path, [*CHECKOUT_MARKERS, "src/weft/test/_checkout.py"])
    assert find_checkout(tmp_path / "src/weft/test/_checkout.py") == tmp_path


def test_an_installed_wheel_inside_another_project_is_not_a_checkout(tmp_path):
    installed = ".venv/lib/site-packages/weft/test/_checkout.py"
    populate(tmp_path, ["pyproject.toml", "AGENTS.md", installed])
    assert find_checkout(tmp_path / installed) is None
