"""Issue #22: the traceability matrix and gap analysis (SPEC R8.1, R8.2) for
the ComCcsds model, from the projection graph, the five thread queries in
queries/, and a trace graph built here from data/fprime-comccsds/trace/.

Trace graph. Requirements are the projection's requirement IRIs, minted by
short name. A test is minted under the spike's trace base; a commit and an
issue are identified by their nasa/fprime URL on github.com. The links:

  requirement oslc_rm:validatedBy test       tests.csv, a REQUIREMENT() tag
  commit trace:changesRequirement requirement  commits.csv, requirement rows
                                               the commit adds or changes
  commit trace:addsTest test                 commits.csv, tests_added
  issue trace:closedBy commit                issues.csv, closing_commit
  issue trace:inferredRequirement requirement  issues.csv, where link_basis
                                               says the link is inferred

Usage: python matrix.py <normative.ttl> <projection.ttl> <trace dir>
                        <out trace.ttl> <out matrix.md> <out matrix.json>
"""

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

from common import HERE, PROJECT_BASE, REPO, TRACE_BASE
from rdflib import RDF, RDFS, Graph, Literal, Namespace, URIRef

OSLC_RM = Namespace("http://open-services.net/ns/rm#")
TRACE = Namespace(f"{TRACE_BASE}vocab#")
TK = Namespace("https://weft.ghostsystems.ai/spike1/toolkit-vocab#")
PROJ = Namespace("https://weft.ghostsystems.ai/thread/0.1.0/")
FPRIME = "https://github.com/nasa/fprime"
QUERIES = REPO / "queries"


def requirement_iri(short_name):
    return URIRef(f"{PROJECT_BASE}requirement/{short_name}")


def test_iri(name):
    return URIRef(f"{TRACE_BASE}test/{name}")


def commit_iri(sha):
    return URIRef(f"{FPRIME}/commit/{sha}")


def issue_iri(number):
    return URIRef(f"{FPRIME}/issues/{number}")


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def split(text):
    return [part for part in text.split(";") if part]


def trace_graph(trace_dir):
    g = Graph()
    g.bind("oslc_rm", OSLC_RM)
    g.bind("trace", TRACE)
    for row in read_csv(trace_dir / "tests.csv"):
        test = test_iri(row["test"])
        g.add((test, RDF.type, TRACE.Test))
        g.add((test, RDFS.label, Literal(row["test"])))
        for short_name in split(row["requirements"]):
            g.add((requirement_iri(short_name), OSLC_RM.validatedBy, test))
    for row in read_csv(trace_dir / "commits.csv"):
        commit = commit_iri(row["commit"])
        g.add((commit, RDF.type, TRACE.Commit))
        g.add((commit, RDFS.label, Literal(f"{row['commit'][:7]} {row['subject']}")))
        for short_name in split(row["requirement_rows_added_or_changed"]):
            g.add((commit, TRACE.changesRequirement, requirement_iri(short_name)))
        for name in split(row["tests_added"]):
            g.add((commit, TRACE.addsTest, test_iri(name)))
    for row in read_csv(trace_dir / "issues.csv"):
        issue = issue_iri(row["issue"])
        g.add((issue, RDF.type, TRACE.Issue))
        g.add((issue, RDFS.label, Literal(f"#{row['issue']} {row['title']}")))
        if row["closing_commit"]:
            g.add((issue, TRACE.closedBy, commit_iri(row["closing_commit"])))
        if row["related_requirement"] and "inferred" in row["link_basis"]:
            g.add((issue, TRACE.inferredRequirement, requirement_iri(row["related_requirement"])))
    return g


def select(graph, path):
    return [
        tuple(None if v is None else str(v) for v in row)
        for row in graph.query(path.read_text(encoding="utf-8"))
    ]


def element_label(normative, iri):
    node = URIRef(iri)
    return str(
        normative.value(node, TK.declaredShortName) or normative.value(node, TK.declaredName) or iri
    )


def link_label(graph, iri):
    return str(graph.value(URIRef(iri), RDFS.label) or iri)


def build(normative, projection, trace):
    data = projection + trace
    rows = {
        str(short_name): {
            "requirement": str(short_name),
            "name": str(normative.value(requirement, TK.declaredName)),
            "satisfiedBy": [],
        }
        for requirement in projection.subjects(RDF.type, PROJ.Requirement)
        for short_name in projection.objects(requirement, PROJ.shortName)
    }
    for _, short_name, element, verdict in select(
        projection, QUERIES / "requirement-satisfied-by.rq"
    ):
        rows[short_name]["satisfiedBy"].append(
            {"element": element_label(normative, element), "verdict": verdict}
        )
    verified = defaultdict(list)
    for requirement, short_name, case in select(projection, QUERIES / "requirement-verified-by.rq"):
        verified[short_name].append(element_label(normative, case))
    links = defaultdict(lambda: defaultdict(list))
    for short_name, kind, basis, target in select(data, HERE / "matrix-links.rq"):
        links[short_name][kind].append(
            {"basis": basis, "target": target, "label": link_label(trace, target)}
        )
    for short_name, row in rows.items():
        row["verificationCases"] = verified[short_name]
        row["tests"] = links[short_name]["test"]
        row["commits"] = links[short_name]["commit"]
        row["issues"] = links[short_name]["issue"]

    claims = [claim for row in rows.values() for claim in row["satisfiedBy"]]
    linked_tests = {t["target"] for row in rows.values() for t in row["tests"]}
    gaps = {
        "no satisfying element": [
            s for _, s in select(projection, QUERIES / "unsatisfied-requirements.rq")
        ],
        "no verification case": [
            s for _, s in select(projection, QUERIES / "unverified-requirements.rq")
        ],
        "no issue": [s for _, s in select(data, HERE / "requirements-without-issue.rq")],
        "component no requirement concerns": [
            s for _, s in select(projection, QUERIES / "orphan-components.rq")
        ],
        "satisfy claim verify reports as violated": [
            f"{s}: {element_label(normative, e)}"
            for _, s, e, v in select(projection, QUERIES / "requirement-satisfied-by.rq")
            if v == "violated"
        ],
    }
    summary = {
        "requirements": len(rows),
        "satisfy claims": len(claims),
        "verdicts": {
            v: sum(c["verdict"] == v for c in claims)
            for v in sorted({c["verdict"] for c in claims})
        },
        "requirements with a tagged test": sum(
            any(t["basis"] == "tag" for t in r["tests"]) for r in rows.values()
        ),
        "requirements with a test by commit": sum(
            any(t["basis"] == "commit-test" for t in r["tests"]) for r in rows.values()
        ),
        "requirements with a commit": sum(bool(r["commits"]) for r in rows.values()),
        "requirements with an issue": sum(bool(r["issues"]) for r in rows.values()),
        "tests": len(set(trace.subjects(RDF.type, TRACE.Test))),
        "tests linked to a requirement": len(linked_tests),
    }
    return {"summary": summary, "matrix": [rows[k] for k in sorted(rows)], "gaps": gaps}


def cell(items, key="label"):
    return "<br>".join(f"{i[key]} ({i['basis']})" for i in items) or "none"


def render(report):
    lines = [
        "# ComCcsds traceability matrix and gap analysis",
        "",
        "Generated by `spike/fprime/matrix.py` (issue #22). Link bases: `tag` is a "
        "`REQUIREMENT()` tag in the test; `commit` is a commit that adds or changes the "
        "requirement's row; `commit-test` is a test that commit added; `closing-commit` is an "
        "issue closed by that commit; `inferred` is an issue link `trace/issues.csv` states as "
        "inferred.",
        "",
        "## Summary",
        "",
        "| Measure | Value |",
        "|---|---|",
        *[f"| {k} | {v} |" for k, v in report["summary"].items()],
        "",
        "## Matrix",
        "",
        "| Requirement | Name | Satisfied by (verdict) | Verification cases | Tests | Commits "
        "| Issues |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in report["matrix"]:
        satisfied = (
            "<br>".join(f"{c['element']} ({c['verdict']})" for c in row["satisfiedBy"]) or "none"
        )
        lines.append(
            f"| {row['requirement']} | {row['name']} | {satisfied} "
            f"| {', '.join(row['verificationCases']) or 'none'} "
            f"| {cell(row['tests'])} | {cell(row['commits'])} | {cell(row['issues'])} |"
        )
    lines += ["", "## Gap analysis", "", "| Gap | Count | Entries |", "|---|---|---|"]
    for kind, entries in report["gaps"].items():
        lines.append(f"| {kind} | {len(entries)} | {', '.join(entries) or 'none'} |")
    return "\n".join(lines) + "\n"


def main():
    normative_ttl, projection_ttl, trace_dir, trace_out, md_out, json_out = sys.argv[1:7]
    normative = Graph().parse(normative_ttl)
    projection = Graph().parse(projection_ttl)
    trace = trace_graph(Path(trace_dir))
    trace.serialize(destination=trace_out, format="turtle")
    report = build(normative, projection, trace)
    Path(md_out).write_text(render(report), encoding="utf-8")
    Path(json_out).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {trace_out} ({len(trace)} triples), {md_out}, {json_out}")
    print(json.dumps(report["summary"]))
    print({k: len(v) for k, v in report["gaps"].items()})


if __name__ == "__main__":
    main()
