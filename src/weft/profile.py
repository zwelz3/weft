"""The profile library package ``WeftProfile`` and its SHACL shapes, as the package ships them.

``docs/profile.md`` documents each stereotype and trace property.
"""

from __future__ import annotations

from pathlib import Path

from rdflib import Graph, URIRef

from weft import __version__
from weft.vocabulary import OSLC_QM, OSLC_RM, PROFILE_PROPERTY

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
"""The property each trace metadata feature is emitted as, by feature name, except
where :func:`trace_property` names another for the annotated element's metaclass."""

VERIFICATION_CASES = frozenset({"VerificationCaseUsage", "VerificationCaseDefinition"})
"""The metaclasses whose ``validatedBy`` keys are emitted as :data:`CASE_TEST_PROPERTY`."""

CASE_TEST_PROPERTY = OSLC_QM.usesTestScript
"""The property a ``validatedBy`` key of a verification case is emitted as (decision 0018)."""

LINK_PROPERTIES = frozenset({*TRACE_PROPERTIES.values(), CASE_TEST_PROPERTY})
"""Every property the trace metadata is emitted as."""


def trace_property(feature: str, metaclass: str) -> URIRef:
    """Return the property a key of the trace feature named ``feature`` is emitted as from
    an element of ``metaclass``.

    Raises:
        KeyError: ``feature`` is not a key of :data:`TRACE_PROPERTIES`.
    """
    if feature == "validatedBy" and metaclass in VERIFICATION_CASES:
        return CASE_TEST_PROPERTY
    return TRACE_PROPERTIES[feature]


def source() -> tuple[str, str]:
    """Return the profile as a ``(source name, text)`` pair for ``weft.toolkit.full_json``."""
    return SOURCE_NAME, SOURCE.read_text(encoding="utf-8")


def shapes() -> Graph:
    """Return the profile's SHACL shapes graph."""
    return Graph().parse(SHAPES, format="turtle")
