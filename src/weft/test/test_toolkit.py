"""Running the toolkit over a project's sources (docs/SPEC.md R2.4)."""

import shutil
from pathlib import Path

import pytest
from rdflib.compare import isomorphic

from weft.normative import derive
from weft.test._model import MODEL, model_sources

toolkit = pytest.importorskip("weft.toolkit")


def copy_model(destination):
    shutil.copytree(MODEL, destination)
    return destination


def test_one_project_at_two_checkout_locations_derives_isomorphic_graphs(
    library, configuration, tmp_path
):
    first = copy_model(tmp_path / "checkout" / "model")
    second = copy_model(tmp_path / "elsewhere" / "deeper" / "copy")
    graphs = [
        derive(toolkit.full_json(root, model_sources(root), library), configuration)
        for root in (first, second)
    ]
    assert len(graphs[0]) > 0
    assert isomorphic(*graphs)


def test_line_ends_do_not_change_element_identifiers(library, tmp_path):
    lf = copy_model(tmp_path / "lf")
    crlf = copy_model(tmp_path / "crlf")
    for path in model_sources(crlf):
        path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    identifiers = [
        {item["elementId"] for item in toolkit.full_json(root, model_sources(root), library)}
        for root in (lf, crlf)
    ]
    assert identifiers[0] == identifiers[1]


def test_a_source_is_named_by_its_path_relative_to_the_project_root(tmp_path):
    assert toolkit.source_name(tmp_path, tmp_path / "sub" / "model.sysml") == "sub/model.sysml"


def test_a_source_outside_the_project_root_is_refused(tmp_path):
    with pytest.raises(ValueError):
        toolkit.source_name(tmp_path / "project", tmp_path / "other" / "model.sysml")


def test_an_unresolved_reference_fails(library, tmp_path):
    source = Path(tmp_path / "model.sysml")
    source.write_text("package P { part a : Missing; }", encoding="utf-8")
    with pytest.raises(
        toolkit.ToolkitError, match=r"model\.sysml:1:\d+: unresolved reference `Missing`"
    ):
        toolkit.full_json(tmp_path, [source], library)


def test_a_source_that_does_not_parse_fails(library, tmp_path):
    source = tmp_path / "model.sysml"
    source.write_text("package P { part first; }", encoding="utf-8")
    with pytest.raises(toolkit.ToolkitError, match=r"model\.sysml does not parse"):
        toolkit.full_json(tmp_path, [source], library)
