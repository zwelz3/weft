"""Issue #22: the dictionary adapter. Converts data/fprime-comccsds's
dictionary table to RDF in the source's own vocabulary (DICT), one record
per row, without reference to the model. The portal query
(portal-dictionary.rq) maps that vocabulary onto the model's classes.

A fault file (faults.csv) changes the table before conversion. Each fault
names a row by kind and name and an action: `set` applies `changes` to the
row, `delete` removes it, and `add` appends a copy of it with `changes`
applied. `changes` is `column=value` pairs separated by `|`.

Usage: python dictionary.py <dictionary.csv> <out.ttl> [<faults.csv>]
"""

import csv
import sys
from pathlib import Path

from common import DICT, DICTIONARY_BASE
from rdflib import RDF, XSD, Graph, Literal, URIRef

KIND_CLASSES = {"command": "Command", "telemetry": "TelemetryChannel", "event": "Event"}
TEXT_COLUMNS = ("telemetryUpdate", "severity", "commandKind", "format", "limits", "annotation")


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def parse_changes(text):
    return dict(pair.split("=", 1) for pair in text.split("|")) if text else {}


def apply_faults(rows, faults):
    rows = [dict(r) for r in rows]
    for fault in faults:
        index = next(
            (
                i
                for i, r in enumerate(rows)
                if r["kind"] == fault["kind"] and r["name"] == fault["name"]
            ),
            None,
        )
        if index is None:
            raise SystemExit(
                f"fault {fault['fault_id']}: no {fault['kind']} row named {fault['name']}"
            )
        changes = parse_changes(fault["changes"])
        if fault["action"] == "set":
            rows[index].update(changes)
        elif fault["action"] == "delete":
            del rows[index]
        elif fault["action"] == "add":
            rows.append({**rows[index], **changes})
        else:
            raise SystemExit(f"fault {fault['fault_id']}: unknown action {fault['action']}")
    return rows


def record_iri(row):
    return URIRef(f"{DICTIONARY_BASE}{row['kind']}/{row['name']}")


def id_literal(text):
    try:
        return Literal(int(text), datatype=XSD.integer)
    except ValueError:
        return Literal(text)


def source_graph(rows):
    g = Graph()
    g.bind("dict", DICT)
    for row in rows:
        record = record_iri(row)
        g.add((record, RDF.type, DICT[KIND_CLASSES.get(row["kind"], row["kind"].capitalize())]))
        g.add((record, DICT.name, Literal(row["name"])))
        if row["id"]:
            g.add((record, DICT.id, id_literal(row["id"])))
        if row["kind"] == "telemetry":
            if row["type_or_params"]:
                g.add((record, DICT.type, Literal(row["type_or_params"])))
        elif row["type_or_params"]:
            for index, param in enumerate(row["type_or_params"].split(";")):
                name, _, type_name = param.partition(":")
                node = URIRef(f"{record}/param/{index}")
                g.add((record, DICT.formalParam, node))
                g.add((node, DICT.paramIndex, Literal(index)))
                g.add((node, DICT.paramName, Literal(name)))
                g.add((node, DICT.paramType, Literal(type_name)))
        for column in TEXT_COLUMNS:
            if row[column]:
                g.add((record, DICT[column], Literal(row[column])))
    return g


def main():
    rows = read_csv(sys.argv[1])
    if len(sys.argv) > 3:
        rows = apply_faults(rows, read_csv(sys.argv[3]))
    g = source_graph(rows)
    g.serialize(destination=sys.argv[2], format="turtle")
    print(f"wrote {sys.argv[2]}: {len(g)} triples from {len(rows)} rows ({Path(sys.argv[1]).name})")


if __name__ == "__main__":
    main()
