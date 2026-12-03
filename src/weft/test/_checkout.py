"""Locate the source checkout the tests read repository files from.

Tests that read documents, decisions, or configuration from the repository
mark themselves with ``needs_checkout``; against an installed wheel those
files are absent and the tests skip.
"""

from __future__ import annotations

from pathlib import Path

import pytest

CHECKOUT_MARKERS = ("pyproject.toml", "AGENTS.md", "src/weft/__init__.py")


def find_checkout(module: Path = Path(__file__)) -> Path | None:
    """Return the Weft repository root above ``module``, or ``None`` outside a checkout."""
    for parent in module.resolve().parents:
        if all((parent / marker).is_file() for marker in CHECKOUT_MARKERS):
            return parent
    return None


_CHECKOUT = find_checkout()

ROOT = _CHECKOUT if _CHECKOUT is not None else Path(__file__).resolve().parent
"""The repository root; meaningful only in tests marked ``needs_checkout``."""

needs_checkout = pytest.mark.skipif(_CHECKOUT is None, reason="not running from a source checkout")
