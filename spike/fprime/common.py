"""Bases, paths, and model readers shared by the issue #22 spike scripts.

Every IRI here is in the spike namespace (spike/namespace.toml); the final
bases wait on zwelz3/weft#15.
"""

import json
from pathlib import Path

from rdflib import Namespace

REPO = Path(__file__).resolve().parents[2]
SPIKE = REPO / "spike"
HERE = SPIKE / "fprime"
OUTPUT = HERE / "output"
DATA = REPO / "data" / "fprime-comccsds"
MODEL_DIR = REPO / "models" / "fprime-comccsds"
PROFILE = SPIKE / "model" / "profile.sysml"

PROJECT_KEY = "fprime-comccsds"
PROJECT_BASE = "https://weft.ghostsystems.ai/spike1/fprime-comccsds/"
LIBRARY_BASE = "https://weft.ghostsystems.ai/spike1/fprime-library/"
DICTIONARY_BASE = "https://weft.ghostsystems.ai/spike1/fprime-dictionary/"
TRACE_BASE = "https://weft.ghostsystems.ai/spike1/fprime-trace/"

LIB = Namespace(LIBRARY_BASE)
DICT = Namespace(DICTIONARY_BASE + "vocab#")

SCALAR_TYPES = {
    "ScalarValues::String": "string",
    "ScalarValues::Integer": "integer",
    "ScalarValues::Natural": "integer",
    "ScalarValues::Real": "double",
    "ScalarValues::Boolean": "boolean",
}


def model_files():
    """The model's source names as the toolkit is given them, relative to the
    repository root (M2: element ids depend on the source names)."""
    names = sorted(p.name for p in MODEL_DIR.glob("*.sysml"))
    return [str(PROFILE.relative_to(REPO))] + [f"models/fprime-comccsds/{n}" for n in names]


def load_elements(full_json):
    elements = json.loads(Path(full_json).read_text(encoding="utf-8"))
    return elements, {e["@id"]: e for e in elements}


def library_ids(library_dir, qualified_names):
    """Map each standard-library qualified name to its interchange id, read
    through the toolkit's Python bindings with the library loaded."""
    import sysmlv2

    session = sysmlv2.Session.from_sources([("probe.sysml", "package Probe;")])
    session.load_library(str(library_dir))
    ids = {}
    for name in qualified_names:
        element = session.resolve(name)
        if element is None:
            raise SystemExit(f"{name} does not resolve in {library_dir}")
        ids[session.element_id(element)] = name
    return ids


def individual_iri(short_name):
    return f"{PROJECT_BASE}individual/{short_name}"
