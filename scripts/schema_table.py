"""Generate the metaclass table the derivation reads from the toolkit's JSON Schema.

Reads ``spec-refs/SysML.schema.json`` from the sysml-toolkit checkout that
``scripts/build_toolkit.py`` makes (``python3 tools/fetch-spec-refs`` in that
checkout places the file), checks its SHA-256 against the toolkit's
``tools/fetch-spec-refs.pins``, and writes each metaclass's ``$id`` and the range
of each of its reference-valued properties to ``src/weft/data/sysml-metaclasses.json``.

Usage::

    python scripts/schema_table.py [--toolkit DIR] [--schema FILE]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tomllib
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
TABLE = ROOT / "src" / "weft" / "data" / "sysml-metaclasses.json"
SCHEMA = "SysML.schema.json"
PINS = Path("tools") / "fetch-spec-refs.pins"


def schema_digest(data: bytes) -> str:
    """Return the SHA-256 of ``data`` with CRLF folded to LF, as the toolkit pins it."""
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def pinned_schema(pins: str) -> tuple[str, str]:
    """Return the SHA-256 and the URL the toolkit's pin file gives ``SysML.schema.json``.

    Raises:
        SystemExit: The pin file has no line for the schema.
    """
    for line in pins.splitlines():
        fields = line.split()
        if len(fields) == 3 and fields[1] == SCHEMA:
            return fields[0], fields[2]
    sys.exit(f"the toolkit's {PINS.as_posix()} pins no {SCHEMA}")


def object_variant(definition: dict[str, Any]) -> dict[str, Any] | None:
    """Return the object schema of a metaclass definition, or ``None`` for a non-metaclass."""
    variants = definition.get("anyOf", [definition])
    for variant in variants:
        if variant.get("type") == "object" and "@type" in variant.get("properties", {}):
            found: dict[str, Any] = variant
            return found
    return None


def reference_range(node: Any) -> str | None:
    """Return the class IRI the schema names as a property's reference target, if any."""
    if not isinstance(node, dict):
        return None
    if "$comment" in node:
        return str(node["$comment"])
    for branch in node.get("oneOf", []) + node.get("anyOf", []):
        found = reference_range(branch)
        if found:
            return found
    return reference_range(node.get("items"))


def metaclasses(schema: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Return each metaclass's ``$id`` and the range of each reference-valued property.

    Raises:
        SystemExit: A range names a class IRI that is no metaclass's ``$id``.
    """
    definitions = schema["$defs"]
    objects = {name: object_variant(definition) for name, definition in definitions.items()}
    names = {definitions[name]["$id"]: name for name, variant in objects.items() if variant}
    table = {}
    for name, variant in sorted(objects.items()):
        if variant is None:
            continue
        references = {}
        for prop, node in sorted(variant["properties"].items()):
            target = reference_range(node)
            if target is None:
                continue
            if target not in names:
                sys.exit(f"{name}.{prop} ranges over {target}, which is no metaclass's $id")
            references[prop] = names[target]
        table[name] = {"id": definitions[name]["$id"], "references": references}
    return table


def render(schema: bytes, toolkit: str, url: str) -> str:
    """Return the table file's text for the schema bytes, the toolkit commit, and the schema URL."""
    header = {
        "generator": "scripts/schema_table.py",
        "toolkit": toolkit,
        "schema": {"file": SCHEMA, "url": url, "sha256": schema_digest(schema)},
    }
    rows = metaclasses(json.loads(schema))
    lines = [f'  "{key}": {json.dumps(value)},' for key, value in header.items()]
    lines.append('  "metaclasses": {')
    lines.extend(
        f"    {json.dumps(name)}: {json.dumps(row, separators=(',', ':'))},"
        for name, row in rows.items()
    )
    lines[-1] = lines[-1].rstrip(",")
    return "{\n" + "\n".join(lines) + "\n  }\n}\n"


def main(argv: list[str] | None = None) -> int:
    """Write the table, or exit non-zero if the schema is not the one the toolkit pins."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--toolkit", type=Path, default=ROOT / "build" / "toolkit" / "sysml-toolkit"
    )
    parser.add_argument("--schema", type=Path, help=f"default: spec-refs/{SCHEMA} in --toolkit")
    args = parser.parse_args(argv)

    toolkit = tomllib.loads((ROOT / "toolkit" / "pins.toml").read_text(encoding="utf-8"))["toolkit"]
    digest, url = pinned_schema((args.toolkit / PINS).read_text(encoding="utf-8"))
    schema = (args.schema or args.toolkit / "spec-refs" / SCHEMA).read_bytes()
    if schema_digest(schema) != digest:
        sys.exit(f"{SCHEMA} has SHA-256 {schema_digest(schema)}; the toolkit pins {digest}")
    TABLE.write_text(render(schema, toolkit, url), encoding="utf-8", newline="\n")
    print(f"wrote {TABLE.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
