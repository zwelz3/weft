"""The profile library package ``WeftProfile`` and its SHACL shapes, as the package ships them.

``docs/profile.md`` documents each stereotype and trace property.
"""

from __future__ import annotations

from pathlib import Path

from rdflib import Graph, URIRef

from weft import __version__
from weft.vocabulary import OSLC_RM, PROFILE_PROPERTY

PACKAGE = "WeftProfile"
"""The profile's qualified name."""

VERSION = __version__
"""The profile's version; the profile and its shapes are released with the package."""

SOURCE = Path(__file__).with_name("library") / "WeftProfile.sysml"
"""The profile's textual notation."""

SOURCE_NAME = "weft/library/WeftProfile.sysml"
"""The source name the profile is given to the toolkit in every project."""

CONFIGURATION = Path(__file__).with_name("library") / "weft.toml"
"""The configuration shipped with the profile, which names its base."""

SHAPES = Path(__file__).with_name("shapes") / "weft-profile.ttl"
"""The profile's SHACL shapes."""

TRACE_LINKS = f"{PACKAGE}::TraceLinks"
"""The qualified name of the trace metadata definition."""

TRACE_PROPERTIES: dict[str, URIRef] = {
    "trackedBy": OSLC_RM.trackedBy,
    "implementedBy": OSLC_RM.implementedBy,
    "validatedBy": OSLC_RM.validatedBy,
    "decidedBy": PROFILE_PROPERTY.decidedBy,
}
"""The property each trace metadata feature is emitted as, by feature name."""


def source() -> tuple[str, str]:
    """Return the profile as a ``(source name, text)`` pair for ``weft.toolkit.full_json``."""
    return SOURCE_NAME, SOURCE.read_text(encoding="utf-8")


def shapes() -> Graph:
    """Return the profile's SHACL shapes graph."""
    return Graph().parse(SHAPES, format="turtle")
