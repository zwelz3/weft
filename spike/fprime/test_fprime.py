"""Regression fence for issue #22. Reads the committed outputs in
spike/fprime/output/ and the data in data/fprime-comccsds/; needs neither
the toolkit nor the normative graph. Run directly:

    python -m pytest -o addopts="" spike/fprime/test_fprime.py
"""

import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import dictionary
import dictionary_holons
import matrix
import pytest
import validate_dictionary
from common import DATA, HERE, MODEL_DIR, OUTPUT, PROJECT_BASE
from rdflib import RDF, Graph, URIRef
from rdflib.namespace import SH

DICTIONARY_CSV = DATA / "instance" / "comccsds-dictionary.csv"
FAULTS_CSV = HERE / "faults.csv"
VERIFICATION_KINDS = {"unit test": "test", "inspection": "inspect"}
REQUIREMENT = re.compile(
    r"requirement <'(?P<id>SVC-[A-Z]+-\d{3})'>.*?VerificationMethodKind::(?P<kind>\w+)", re.DOTALL
)
NOT_FROM_DICTIONARY = {"FormalParameter_byReference"}
NOT_FROM_INDIVIDUALS = {
    "ComQueue_bufferQueueIn",
    "ComQueue_bufferReturnOut",
    "ComQueue_comPacketQueueIn",
    "ComQueue_comStatusIn",
    "ComQueue_dataOut",
    "ComQueue_dataReturnIn",
    "ComQueue_run",
}


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def load(name):
    return Graph().parse(OUTPUT / name)


@pytest.fixture(scope="module")
def layers():
    return load("shapes.ttl"), load("individuals.ttl"), load("ontology.ttl")


def test_model_states_each_requirement_with_its_verification_method():
    text = "\n".join(p.read_text(encoding="utf-8") for p in sorted(MODEL_DIR.glob("*.sysml")))
    modeled = {m["id"]: m["kind"] for m in REQUIREMENT.finditer(text)}
    expected = {
        r["id"]: VERIFICATION_KINDS[r["verification"].strip().lower()]
        for r in read_csv(DATA / "requirements.csv")
    }
    assert modeled == expected


def test_satisfy_claims_follow_the_trace_table_and_the_component_column():
    claims = {
        (r["requirement"], c["element"])
        for r in json.loads((OUTPUT / "matrix.json").read_text())["matrix"]
        for c in r["satisfiedBy"]
    }
    comqueue = {
        (r["id"], "ComCcsds.comQueue")
        for r in read_csv(DATA / "requirements.csv")
        if r["component"] == "Svc::ComQueue"
    }
    named = {}
    for row in read_csv(DATA / "trace" / "satisfied-by.csv"):
        named[row["requirement"]] = sorted(re.findall(r"`([A-Za-z]+)`", row["satisfied_by"]))
    comccsds = {(r, e) for r, e in claims if r.startswith("SVC-COMCCSDS")}
    assert claims - comccsds == comqueue
    assert {r for r, _ in comccsds} == set(named)
    assert {(r, e.removeprefix("ComCcsds.")) for r, e in comccsds} == {
        ("SVC-COMCCSDS-001", "framer"),
        ("SVC-COMCCSDS-001", "spacePacketFramer"),
        ("SVC-COMCCSDS-002", "frameAccumulator"),
        ("SVC-COMCCSDS-003", "fprimeRouter"),
        ("SVC-COMCCSDS-004", "Subtopology"),
        ("SVC-COMCCSDS-005", "FramingSubtopology"),
        ("SVC-COMCCSDS-006", "ComCcsdsConfig"),
        ("SVC-COMCCSDS-007", "SpacePacket"),
        ("SVC-COMCCSDS-007", "SpacePacketFraming"),
        ("SVC-COMCCSDS-007", "TmTcFraming"),
    }
    assert "tmFramer" in named["SVC-COMCCSDS-001"]


def required_properties(shapes, class_local_name):
    found = set()
    for shape in shapes.subjects(SH.targetClass, None):
        if str(shapes.value(shape, SH.targetClass)).rsplit("/", 1)[-1] != class_local_name:
            continue
        for prop in shapes.objects(shape, SH.property):
            path = shapes.value(prop, SH.path)
            lower = shapes.value(prop, SH.minCount)
            if isinstance(path, URIRef) and lower is not None and int(lower) > 0:
                found.add(str(path).rsplit("/", 1)[-1])
    return found


def test_violation_shapes_on_dictionary_classes_are_satisfiable_except_byreference(layers):
    shapes = layers[0]
    query = validate_dictionary.PORTAL_QUERY.read_text(encoding="utf-8")
    emitted = set(re.findall(r"prop:(\w+)", query))
    classes = set(re.findall(r"class:(\w+)", query))
    required = set().union(*(required_properties(shapes, c) for c in classes))
    assert required - emitted == NOT_FROM_DICTIONARY


def test_violation_shapes_on_component_individuals_are_satisfiable_except_ports(layers):
    shapes, individuals, _ = layers
    missing = set()
    for subject, cls in individuals.subject_objects(RDF.type):
        for name in required_properties(shapes, str(cls).rsplit("/", 1)[-1]):
            path = next(p for p in shapes.objects(None, SH.path) if str(p).endswith(f"/{name}"))
            if individuals.value(subject, path) is None:
                missing.add(name)
    assert missing == NOT_FROM_INDIVIDUALS


def test_step6_counts_regenerate(layers):
    shapes, individuals, ontology = layers
    query = validate_dictionary.PORTAL_QUERY.read_text(encoding="utf-8")
    published = dictionary.read_csv(DICTIONARY_CSV)
    faults = dictionary.read_csv(FAULTS_CSV)
    committed = json.loads((OUTPUT / "step6.json").read_text())
    clean = validate_dictionary.validate(published, shapes, individuals, ontology, query)
    faulted = validate_dictionary.validate(
        dictionary.apply_faults(published, faults), shapes, individuals, ontology, query
    )
    assert clean["results"] == committed["published"]["results"] == 33
    assert faulted["results"] == committed["faulted"]["results"] == 47
    caught = {f["fault_id"] for f in committed["faulted"]["fault_rows"] if f["caught"]}
    assert caught == {f"F{n:02d}" for n in range(1, 12)} - {"F09"}
    for fault in committed["faulted"]["fault_rows"]:
        focus = validate_dictionary.fault_focus(
            next(f for f in faults if f["fault_id"] == fault["fault_id"])
        )
        assert (fault["check"] in faulted["by_focus"].get(focus, set())) == fault["caught"]


def test_step7_attributes_results_as_step6_and_reports_the_undefined_kind(layers):
    shapes, individuals, ontology = layers
    texts = {
        "normative": "",
        "ontology": ontology.serialize(format="turtle"),
        "instances": individuals.serialize(format="turtle"),
        "shapes": shapes.serialize(format="turtle"),
    }
    query = validate_dictionary.PORTAL_QUERY.read_text(encoding="utf-8")
    rows = dictionary.apply_faults(
        dictionary.read_csv(DICTIONARY_CSV), dictionary.read_csv(FAULTS_CSV)
    )
    report = dictionary_holons.run(rows, texts, query)
    step6 = validate_dictionary.validate(rows, shapes, individuals, ontology, query)
    for mode in ("fail_on_breach", "inject_and_validate"):
        assert report[mode]["results_by_focus"] == {
            k: sorted(v) for k, v in sorted(step6["by_focus"].items())
        }
        assert report[mode]["untargeted_dictionary_records"] == [
            "parameter/ComCcsds.commsBufferManager.EmptyBuffs"
        ]
    assert report["fail_on_breach"]["untargeted_by_severity"] == {"Violation": 1}
    assert report["fail_on_breach"]["injected_into_after_rollback"] == []
    assert report["inject_and_validate"]["injected_into"] == ["instances"]


def test_faults_apply_by_kind_and_name():
    rows = dictionary.read_csv(DICTIONARY_CSV)
    faulted = dictionary.apply_faults(rows, dictionary.read_csv(FAULTS_CSV))
    names = {(r["kind"], r["name"]) for r in faulted}
    assert ("telemetry", "ComCcsds.comQueue.buffManagedDropped") not in names
    assert ("telemetry", "ComCcsds.comQueue.comQueueOverflowCount") in names
    assert ("parameter", "ComCcsds.commsBufferManager.EmptyBuffs") in names
    assert len(faulted) == len(rows) + 2
    with pytest.raises(SystemExit):
        dictionary.apply_faults(
            rows,
            [{"fault_id": "X", "kind": "event", "name": "missing", "changes": "", "action": "set"}],
        )


def test_trace_links_reach_the_requirements_the_trace_tables_name():
    trace = matrix.trace_graph(DATA / "trace")
    data = load("projection.ttl") + trace
    links = {}
    for short_name, kind, basis, target in matrix.select(data, HERE / "matrix-links.rq"):
        links.setdefault(short_name, set()).add((kind, basis, target.rsplit("/", 1)[-1]))
    assert set(links) == {
        "SVC-COMQUEUE-010",
        "SVC-COMQUEUE-011",
        "SVC-COMQUEUE-012",
        "SVC-COMQUEUE-013",
    }
    assert links["SVC-COMQUEUE-010"] == {("issue", "inferred", "5011")}
    assert ("issue", "inferred", "5901") in links["SVC-COMQUEUE-011"]
    assert ("issue", "closing-commit", "3598") in links["SVC-COMQUEUE-012"]
    tagged = {t for k, b, t in links["SVC-COMQUEUE-013"] if b == "tag"}
    assert len(tagged) == 5
    assert tagged == {t for k, b, t in links["SVC-COMQUEUE-013"] if b == "commit-test"}
    requirement_iris = {str(s) for s in trace.subjects() if str(s).startswith(PROJECT_BASE)}
    assert requirement_iris == {f"{PROJECT_BASE}requirement/SVC-COMQUEUE-013"}
