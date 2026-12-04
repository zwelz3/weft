"""The one definition of the namespace of Weft's own vocabulary.

The namespace is a draft until zwelz3/weft#15 chooses its domain, and every
term minted under it is a draft term (AGENTS.md rule 3).
"""

from rdflib import Namespace

NAMESPACE = "https://example.org/weft/"
"""The draft namespace of Weft's own vocabulary."""

TOOLKIT_PROPERTY = Namespace(f"{NAMESPACE}toolkit-vocab#")
"""The draft namespace of the normative graph's properties, one term per toolkit JSON key."""
