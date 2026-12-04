"""The stand-in model the derivation tests run on, and where its standard library is.

The stand-in model is a copy of spike 1's pump system, and the corpus model
under ``models/profile-corpus/`` imports the profile. ``WEFT_SYSML_LIBRARY``
names the standard library directory; without it, the tests use the one in the
toolkit checkout ``scripts/build_toolkit.py`` makes.
"""

from pathlib import Path

from weft.test._checkout import ROOT

LIBRARY_VARIABLE = "WEFT_SYSML_LIBRARY"
BUILT_LIBRARY = ROOT / "build/toolkit/sysml-toolkit/spec-refs/SysML-v2-Release/sysml.library"
MODEL = Path(__file__).parent / "data" / "pump-system"
CORPUS = ROOT / "models" / "profile-corpus"
"""The profile's corpus model; present only in a source checkout."""


def model_sources(root: Path) -> list[Path]:
    """Return the model's source files under ``root``."""
    return sorted(root.glob("*.sysml"))
