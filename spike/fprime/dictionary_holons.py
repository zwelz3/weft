"""Issue #22 step 7: load the F Prime dictionary as a source holon and the
ComCcsds model as a version holon joined by a portal (decision 0003), using
holonic's in-memory rdflib backend, and traverse the portal once for the
published table and once for the table with faults.csv applied.

The version holon's interiors are the component individuals (registered
first, as the layer the dictionary records join), the class hierarchy, and
the normative graph; its boundary is the derived shapes. The portal carries
portal-dictionary.rq.

Each table is traversed twice on a fresh dataset. With fail_on_breach,
holonic checks only the injected nodes for untargeted types, at Violation
severity, and rolls the injection back when the membrane is compromised.
Without it, the records stay injected and the result covers every interior
node, untargeted ones at Info severity. Shape results are attributed to rows
and checks as validate_dictionary.py attributes them, so the two steps'
counts can be compared.

Usage: python dictionary_holons.py <dictionary.csv> <faults.csv> <normative.ttl> <ontology.ttl>
                                     <individuals.ttl> <shapes.ttl> <out.json>
"""

import json
import sys
import time
from collections import Counter, defaultdict
from importlib import metadata
from pathlib import Path

import holonic
from common import DICTIONARY_BASE, PROJECT_BASE
from dictionary import apply_faults, read_csv, source_graph
from holonic.model import MembraneBreachError
from validate_dictionary import PORTAL_QUERY, check_key, focus_key

HOLON_BASE = f"{PROJECT_BASE}holon/"
SOURCE_HOLON = f"{HOLON_BASE}dictionary"
VERSION_HOLON = f"{HOLON_BASE}version"
PORTAL = f"{PROJECT_BASE}portal/dictionary-to-version"
INTERIORS = ("instances", "ontology", "normative")


def holonic_commit():
    dist = metadata.distribution("holonic")
    direct_url = dist.read_text("direct_url.json")
    if direct_url:
        commit = json.loads(direct_url).get("vcs_info", {}).get("commit_id")
        if commit:
            return commit
    return dist.version


def build(rows, layers, query_text):
    ds = holonic.HolonicDataset()
    ds.add_holon(SOURCE_HOLON, "F Prime ComCcsds dictionary", holon_type="cga:DataHolon")
    ds.add_interior(SOURCE_HOLON, source_graph(rows).serialize(format="turtle"))
    ds.add_holon(VERSION_HOLON, "ComCcsds model version", holon_type="cga:DataHolon")
    for name in INTERIORS:
        ds.add_interior(VERSION_HOLON, layers[name], graph_iri=f"{VERSION_HOLON}/interior/{name}")
    ds.add_boundary(VERSION_HOLON, layers["shapes"])
    ds.add_portal(
        PORTAL, SOURCE_HOLON, VERSION_HOLON, query_text, label="dictionary records to model classes"
    )
    return ds


def injected_into(ds):
    return [
        name
        for name in INTERIORS
        if any(
            str(s).startswith(DICTIONARY_BASE)
            for s in ds.backend.get_graph(f"{VERSION_HOLON}/interior/{name}").subjects()
        )
    ]


def describe(result):
    by_focus = defaultdict(set)
    for violation in result.shape_violations:
        by_focus[focus_key(violation.focus_node or "")].add(
            check_key(violation.shape_iri or "", violation.path or "")
        )
    injected_untargeted = sorted(
        focus_key(u.focus_node)
        for u in result.untargeted
        if u.focus_node.startswith(DICTIONARY_BASE)
    )
    return {
        "conforms": result.conforms,
        "health": result.health.value,
        "violations": len(result.violations),
        "warnings": len(result.warnings),
        "infos": len(result.infos),
        "untargeted": len(result.untargeted),
        "untargeted_by_severity": dict(
            sorted(Counter(u.severity for u in result.untargeted).items())
        ),
        "untargeted_dictionary_records": injected_untargeted,
        "results_by_focus": {k: sorted(v) for k, v in sorted(by_focus.items())},
    }


def run(rows, layers, query_text):
    ds = build(rows, layers, query_text)
    started = time.perf_counter()
    try:
        _, result = ds.traverse(SOURCE_HOLON, VERSION_HOLON, fail_on_breach=True)
        breach = None
    except MembraneBreachError as error:
        result, breach = error.result, str(error)
    fail_closed = {
        **describe(result),
        "breach": breach,
        "injected_into_after_rollback": injected_into(ds),
    }
    fail_closed_seconds = time.perf_counter() - started

    ds = build(rows, layers, query_text)
    started = time.perf_counter()
    projected, result = ds.traverse(SOURCE_HOLON, VERSION_HOLON)
    open_run = {
        **describe(result),
        "projected_triples": len(projected),
        "injected_into": injected_into(ds),
    }
    open_seconds = time.perf_counter() - started
    print(
        f"traversal and validation took {fail_closed_seconds:.1f} s with fail_on_breach, "
        f"{open_seconds:.1f} s without"
    )
    return {"fail_on_breach": fail_closed, "inject_and_validate": open_run}


def main():
    csv_path, faults_path, normative, ontology, individuals, shapes, out_json = sys.argv[1:8]
    layers = {
        "normative": Path(normative).read_text(encoding="utf-8"),
        "ontology": Path(ontology).read_text(encoding="utf-8"),
        "instances": Path(individuals).read_text(encoding="utf-8"),
        "shapes": Path(shapes).read_text(encoding="utf-8"),
    }
    query_text = PORTAL_QUERY.read_text(encoding="utf-8")
    published = read_csv(csv_path)
    faulted = apply_faults(published, read_csv(faults_path))
    report = {
        "holonic": holonic_commit(),
        "published": run(published, layers, query_text),
        "faulted": run(faulted, layers, query_text),
    }
    Path(out_json).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for table in ("published", "faulted"):
        for mode in ("fail_on_breach", "inject_and_validate"):
            r = report[table][mode]
            print(
                f"{table}, {mode}: conforms={r['conforms']} health={r['health']} "
                f"violations={r['violations']} "
                f"untargeted={r['untargeted']} {r['untargeted_by_severity']} "
                f"dictionary records untargeted={r['untargeted_dictionary_records']} "
                f"breach={r.get('breach')} "
                f"injected={r.get('injected_into', r.get('injected_into_after_rollback'))}"
            )


if __name__ == "__main__":
    main()
