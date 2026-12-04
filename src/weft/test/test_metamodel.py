"""The packaged metaclass table agrees with the toolkit's JSON Schema.

The schema is OMG's and is not redistributed, so the comparison runs where a
toolkit checkout holds it (``python3 tools/fetch-spec-refs`` in the checkout
``scripts/build_toolkit.py`` makes) or where ``WEFT_SYSML_SCHEMA`` names it.
"""

import importlib.util
import os
from pathlib import Path

import pytest
from rdflib import URIRef

from weft.metamodel import TABLE, load_metamodel
from weft.test._checkout import ROOT, needs_checkout

TOOLKIT = ROOT / "build" / "toolkit" / "sysml-toolkit"
SCHEMA_VARIABLE = "WEFT_SYSML_SCHEMA"


@pytest.fixture
def schema_table():
    spec = importlib.util.spec_from_file_location("schema_table", ROOT / "scripts/schema_table.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def schema():
    path = Path(os.environ.get(SCHEMA_VARIABLE, TOOLKIT / "spec-refs" / "SysML.schema.json"))
    if not path.is_file():
        pytest.skip(f"no SysML.schema.json: set {SCHEMA_VARIABLE} or run tools/fetch-spec-refs")
    return path.read_bytes()


@needs_checkout
def test_the_table_is_generated_from_the_schema(schema_table, schema):
    table = ROOT / "src" / "weft" / "data" / TABLE
    url = "https://www.omg.org/spec/SysML/20250201/SysML.json"
    expected = schema_table.render(schema, load_metamodel().toolkit, url)
    assert table.read_text(encoding="utf-8") == expected


@needs_checkout
def test_the_tables_schema_digest_is_the_toolkits_pin(schema_table):
    pins = TOOLKIT / schema_table.PINS
    if not pins.is_file():
        pytest.skip("no toolkit checkout: run scripts/build_toolkit.py")
    digest, _ = schema_table.pinned_schema(pins.read_text(encoding="utf-8"))
    assert load_metamodel().schema_sha256 == digest


def test_every_metaclass_is_typed_in_the_sysml_namespace():
    metaclasses = load_metamodel().metaclasses
    assert metaclasses
    for name, metaclass in metaclasses.items():
        assert metaclass.iri == URIRef(f"https://www.omg.org/spec/SysML/20250201/{name}")
        assert set(metaclass.references.values()) <= set(metaclasses)
