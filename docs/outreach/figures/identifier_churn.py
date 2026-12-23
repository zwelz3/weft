"""Write identifier-churn.svg, Figure 3 of the OpenMBEE 2027 paper.

Reads spike/measurements/m1.json and spike/measurements/m2.json (spike 1's M1
and M2, sysml-toolkit 0.10.2) from the repository root given as the first
argument, or the root this file is in. Writes the SVG next to this file.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[2]
OUT = HERE / "identifier-churn.svg"

LABELS = {
    "rename": "Rename a part definition",
    "insert": "Insert among named members",
    "insert-above-anonymous": "Insert above the satisfy usages",
    "move": "Move a requirement across packages",
    "move-within-package": "Move an interface within a package",
    "reorder": "Reorder two parts",
    "extract": "Extract a definition (toolkit refactoring)",
}
EDITED = "#257de0"
UNTOUCHED = "#f47230"
INK = "#1a1a1a"
MUTED = "#5c5c5c"
GRID = "#e3e3e3"

LEFT, PLOT_W, TOP, ROW_H, BAR_H = 262, 360, 62, 38, 11


def rows() -> list[tuple[str, int | None, int | None, int, int]]:
    """Return (label, edited hit, edited total, untouched hit, untouched total) per row."""
    m1 = json.loads((ROOT / "spike/measurements/m1.json").read_text(encoding="utf-8"))
    m2 = json.loads((ROOT / "spike/measurements/m2.json").read_text(encoding="utf-8"))
    out: list[tuple[str, int | None, int | None, int, int]] = []
    for row in m1["rows"]:
        edited = row["edited_ids"]
        out.append(
            (
                LABELS[row["edit"]],
                row["edited_changed"] + row["edited_kept_but_reassigned"] if edited else None,
                edited or None,
                row["untouched_changed"] + row["untouched_kept_but_reassigned"],
                row["untouched_ids"],
            )
        )
    paths = m2["same-project-absolute-paths"]
    out.append(
        (
            "Same model, two checkout paths (M2)",
            None,
            None,
            paths["a_ids"] - paths["shared"],
            paths["a_ids"],
        )
    )
    return out


def bar(y: float, hit: int, total: int, color: str) -> str:
    """Return a bar anchored at the baseline with a rounded data end, and its label."""
    share = hit / total
    width = PLOT_W * share
    label_x = LEFT + width + 5
    text = f'<text x="{label_x:.1f}" y="{y + BAR_H - 2:.1f}" fill="{INK}">{share:.0%}</text>'
    if width == 0:
        return text
    r = min(4.0, width)
    shape = (
        f'<path d="M{LEFT} {y}h{width - r:.1f}a{r} {r} 0 0 1 {r} {r}v{BAR_H - 2 * r}'
        f'a{r} {r} 0 0 1 {-r} {r}h{-(width - r):.1f}z" fill="{color}"/>'
    )
    return shape + text


def svg() -> str:
    """Return the figure as SVG text."""
    data = rows()
    height = TOP + ROW_H * len(data) + 44
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 {height}" width="720" '
        f'height="{height}" font-family="Helvetica, Arial, sans-serif" font-size="12" '
        'role="img" aria-labelledby="t">',
        '<title id="t">Share of sysml-toolkit identifiers changed or reassigned per edit, '
        "spike 1 M1 and M2</title>",
        f'<rect width="720" height="{height}" fill="#fff"/>',
        f'<rect x="{LEFT}" y="14" width="12" height="12" rx="2" fill="{EDITED}"/>',
        f'<text x="{LEFT + 18}" y="24" fill="{INK}">Identifiers of the edited elements</text>',
        f'<rect x="{LEFT}" y="32" width="12" height="12" rx="2" fill="{UNTOUCHED}"/>',
        f'<text x="{LEFT + 18}" y="42" fill="{INK}">Identifiers of elements the edit did not '
        "touch</text>",
    ]
    bottom = TOP + ROW_H * len(data)
    for tick in range(0, 101, 25):
        x = LEFT + PLOT_W * tick / 100
        parts.append(f'<path d="M{x} {TOP - 4}V{bottom}" stroke="{GRID}"/>')
        parts.append(
            f'<text x="{x}" y="{bottom + 16}" fill="{MUTED}" text-anchor="middle">{tick}%</text>'
        )
    parts.append(
        f'<text x="{LEFT + PLOT_W / 2}" y="{bottom + 34}" fill="{MUTED}" text-anchor="middle">'
        "Identifiers changed or reassigned</text>"
    )
    for i, (label, e_hit, e_total, u_hit, u_total) in enumerate(data):
        y = TOP + ROW_H * i + 6
        parts.append(
            f'<text x="{LEFT - 10}" y="{y + BAR_H + 4}" fill="{INK}" text-anchor="end">'
            f"{label}</text>"
        )
        if e_total is None:
            parts.append(
                f'<text x="{LEFT + 5}" y="{y + BAR_H - 2}" fill="{MUTED}" font-style="italic">'
                f"{'no edit' if i == len(data) - 1 else 'none edited'}</text>"
            )
        else:
            parts.append(bar(y, e_hit or 0, e_total, EDITED))
        parts.append(bar(y + BAR_H + 2, u_hit, u_total, UNTOUCHED))
    parts.append(f'<path d="M{LEFT} {TOP - 4}V{bottom}" stroke="{MUTED}"/>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    OUT.write_text(svg(), encoding="utf-8")
