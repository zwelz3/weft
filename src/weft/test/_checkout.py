"""Locate the source checkout the tests read repository files from.

Tests that read documents, decisions, or configuration from the repository
mark themselves with ``needs_checkout``; against an installed wheel those
files are absent and the tests skip.
"""

from __future__ import annotations

from pathlib import Path

import pytest


def find_checkout() -> Path | None:
    """Return the repository root above this file, or ``None`` outside a checkout."""
    for parent in Path(__file__).resolve().parents:
        if (parent / "pyproject.toml").is_file() and (parent / "AGENTS.md").is_file():
            return parent
    return None


_CHECKOUT = find_checkout()

ROOT = _CHECKOUT if _CHECKOUT is not None else Path(__file__).resolve().parent
"""The repository root; meaningful only in tests marked ``needs_checkout``."""

needs_checkout = pytest.mark.skipif(_CHECKOUT is None, reason="not running from a source checkout")
