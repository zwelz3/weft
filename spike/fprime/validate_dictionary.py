"""Issue #22 step 6: validate the F Prime dictionary against the shapes
derived from the model, once as published and once with the faults in
faults.csv, and count faults caught and false positives as M6 does
(spike/RESULTS.md).

The data graph is what the step 7 portal delivers to the version holon: the
dictionary's source graph mapped by portal-dictionary.rq, together with the
component individuals and the class hierarchy derived from the model.

A result belongs to a row when its focus node is the row's record or one of
the record's formal parameters, and to a component when its focus node is a
component individual. A result's check is the local name of its property
path for a property shape, and of its source shape for the shapes derive.py
names (a component's entry shapes). A fault is caught when a result has the
fault's focus and check. A row with any result is a false positive when it
is in the published table, or when it is in the faulted table and no fault
changed, removed, or added it.

Usage: python validate_dictionary.py <shapes.ttl> <individuals.ttl> <ontology.ttl>
                                     <dictionary.csv> <faults.csv> <out.json>
"""

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import pyshacl
from common import DICTIONARY_BASE, LIBRARY_BASE, PROJECT_BASE
from dictionary import apply_faults, parse_changes, read_csv, record_iri, source_graph
from rdflib import Graph, URIRef
from rdflib.namespace import SH

PORTAL_QUERY = Path(__file__).with_name("portal-dictionary.rq")
INDIVIDUAL_PREFIX = f"{PROJECT_BASE}individual/"
PARAM_SUFFIX = re.compile(r"/param/\d+$")


def map_records(source, query_text):
    mapped = Graph()
    for triple in source.query(query_text):
        mapped.add(triple)
    return mapped


def focus_key(node):
    text = PARAM_SUFFIX.sub("", str(node))
    if text.startswith(DICTIONARY_BASE):
        return text[len(DICTIONARY_BASE) :]
    if text.startswith(INDIVIDUAL_PREFIX):
        return "component:" + text[len(INDIVIDUAL_PREFIX) :]
    return text


def check_key(shape, path):
    if f"{LIBRARY_BASE}shape/" in shape:
        return shape.rsplit("/", 1)[-1]
    if path.startswith(LIBRARY_BASE):
        return path.rsplit("/", 1)[-1]
    return shape.rsplit("/", 1)[-1].removesuffix("-shape")


def check_name(results, result):
    shape = results.value(result, SH.sourceShape)
    path = results.value(result, SH.resultPath)
    return check_key(str(shape), str(path) if isinstance(path, URIRef) else "")


def validate(rows, shapes, individuals, ontology, query_text):
    source = source_graph(rows)
    data = map_records(source, query_text) + individuals + ontology
    conforms, results, _ = pyshacl.validate(data, shacl_graph=shapes, inference="none")
    by_focus = defaultdict(set)
    count = 0
    for result in results.objects(predicate=SH.result):
        count += 1
        by_focus[focus_key(results.value(result, SH.focusNode))].add(check_name(results, result))
    return {
        "conforms": bool(conforms),
        "results": count,
        "by_focus": by_focus,
        "source_triples": len(source),
    }


def row_key(row):
    return str(record_iri(row))[len(DICTIONARY_BASE) :]


def faulted_row_key(fault):
    changes = parse_changes(fault["changes"])
    return f"{changes.get('kind', fault['kind'])}/{changes.get('name', fault['name'])}"


def fault_focus(fault):
    return faulted_row_key(fault) if fault["focus"] == "row" else fault["focus"]


def touched_keys(faults):
    keys = set()
    for fault in faults:
        keys.add(faulted_row_key(fault))
        if fault["action"] != "add":
            keys.add(f"{fault['kind']}/{fault['name']}")
    return keys


def summarize(run, row_keys):
    flagged_rows = {k: sorted(v) for k, v in run["by_focus"].items() if k in row_keys}
    components = {k: sorted(v) for k, v in run["by_focus"].items() if k.startswith("component:")}
    return {
        "conforms": run["conforms"],
        "results": run["results"],
        "rows": len(row_keys),
        "rows_flagged": len(flagged_rows),
        "flagged_rows": dict(sorted(flagged_rows.items())),
        "component_results": dict(sorted(components.items())),
        "checks_on_rows": sorted({c for v in flagged_rows.values() for c in v}),
    }


def main():
    shapes_ttl, individuals_ttl, ontology_ttl, csv_path, faults_path, out_json = sys.argv[1:7]
    shapes = Graph().parse(shapes_ttl)
    individuals = Graph().parse(individuals_ttl)
    ontology = Graph().parse(ontology_ttl)
    query_text = PORTAL_QUERY.read_text(encoding="utf-8")

    published = read_csv(csv_path)
    faults = read_csv(faults_path)
    faulted = apply_faults(published, faults)

    clean_run = validate(published, shapes, individuals, ontology, query_text)
    fault_run = validate(faulted, shapes, individuals, ontology, query_text)

    touched = touched_keys(faults)
    untouched = {row_key(r) for r in faulted} - touched
    fault_rows = []
    for fault in faults:
        focus = fault_focus(fault)
        checks = fault_run["by_focus"].get(focus, set())
        fault_rows.append(
            {
                "fault_id": fault["fault_id"],
                "fault": fault["fault"],
                "focus": focus,
                "check": fault["check"],
                "caught": fault["check"] in checks,
                "other_checks_on_focus": sorted(checks - {fault["check"]}),
            }
        )

    report = {
        "published": summarize(clean_run, {row_key(r) for r in published}),
        "faulted": {
            **summarize(fault_run, untouched),
            "faults": len(faults),
            "caught": sum(f["caught"] for f in fault_rows),
            "fault_rows": fault_rows,
        },
        "source_triples": clean_run["source_triples"],
    }
    Path(out_json).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    p, f = report["published"], report["faulted"]
    print(
        f"published table: conforms={p['conforms']}, {p['results']} results, "
        f"{p['rows_flagged']}/{p['rows']} rows flagged on "
        f"{', '.join(p['checks_on_rows']) or 'nothing'}; "
        f"component results {p['component_results']}"
    )
    print(
        f"faulted table: {f['caught']}/{f['faults']} faults caught on their own check; "
        f"{f['rows_flagged']}/{f['rows']} untouched rows flagged"
    )
    for row in fault_rows:
        print(
            f"  {row['fault_id']} {row['fault']}: caught={row['caught']} "
            f"other={row['other_checks_on_focus']}"
        )


if __name__ == "__main__":
    main()
