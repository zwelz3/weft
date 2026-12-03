"""Issue #22: the whole F Prime run in one command, from the model files to
the step 6 and step 7 reports and the traceability matrix.

Run from the repository root with the venv active (rdflib, pyshacl,
holonic, the toolkit's Python bindings) and SYSMLV2_CACHE_DIR set to a
writable directory:

    python spike/fprime/run.py <sysmlv2 binary> <sysml.library dir> <toolkit checkout> <out-dir>

<toolkit checkout> is a sysml-toolkit checkout whose spec-refs/ holds
KerML.schema.json and SysML.schema.json (spike/normative/ranges.py reads
them). The full-json export and the normative graph go to <out-dir>; every
other output goes to spike/fprime/output/, and normative.json there records
the normative graph's size and SHA-256.
"""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

from common import DATA, HERE, OUTPUT, PROJECT_KEY, REPO, SPIKE, model_files

PYTHON = sys.executable


def run(*args, env=None, stdout=None):
    print("$", " ".join(str(a) for a in args), flush=True)
    subprocess.run([str(a) for a in args], cwd=REPO, check=True, env=env, stdout=stdout)


def main():
    toolkit, library, checkout, out_dir = sys.argv[1:5]
    out = Path(out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    OUTPUT.mkdir(exist_ok=True)
    files = model_files()
    full_json = out / "full.json"
    normative = out / f"{PROJECT_KEY}.ttl"
    verify = OUTPUT / "verify.txt"
    dictionary_csv = DATA / "instance" / "comccsds-dictionary.csv"
    faults = HERE / "faults.csv"

    run(toolkit, "check", "--strict", "--lib", library, *files)
    run(toolkit, "convert", "--lib", library, "--to", "full-json", *files, "-o", full_json)
    run(
        PYTHON,
        SPIKE / "normative" / "convert.py",
        full_json,
        PROJECT_KEY,
        SPIKE / "namespace.toml",
        normative,
        env={**os.environ, "SYSMLV2_TOOLKIT_SRC": str(Path(checkout).resolve())},
    )
    with verify.open("w", encoding="utf-8") as f:
        subprocess.run(
            [toolkit, "verify", "--lib", library, *files], check=False, cwd=REPO, stdout=f
        )
    run(
        PYTHON,
        SPIKE / "projection" / "project.py",
        normative,
        verify,
        OUTPUT / "projection.ttl",
        REPO / "queries",
    )
    run(
        PYTHON,
        HERE / "derive.py",
        full_json,
        library,
        OUTPUT / "shapes.ttl",
        OUTPUT / "individuals.ttl",
    )
    run(
        PYTHON,
        SPIKE / "export" / "owl_export.py",
        full_json,
        "https://weft.ghostsystems.ai/spike1/fprime-library/",
        OUTPUT / "ontology.ttl",
        OUTPUT / "COVERAGE.md",
    )
    run(PYTHON, HERE / "dictionary.py", dictionary_csv, OUTPUT / "dictionary.ttl")
    run(PYTHON, HERE / "dictionary.py", dictionary_csv, OUTPUT / "dictionary-faulted.ttl", faults)
    layers = [OUTPUT / "shapes.ttl", OUTPUT / "individuals.ttl", OUTPUT / "ontology.ttl"]
    run(
        PYTHON,
        HERE / "validate_dictionary.py",
        *layers,
        dictionary_csv,
        faults,
        OUTPUT / "step6.json",
    )
    run(
        PYTHON,
        HERE / "dictionary_holons.py",
        dictionary_csv,
        faults,
        normative,
        OUTPUT / "ontology.ttl",
        OUTPUT / "individuals.ttl",
        OUTPUT / "shapes.ttl",
        OUTPUT / "step7.json",
    )
    run(
        PYTHON,
        HERE / "matrix.py",
        normative,
        OUTPUT / "projection.ttl",
        DATA / "trace",
        OUTPUT / "trace.ttl",
        OUTPUT / "MATRIX.md",
        OUTPUT / "matrix.json",
    )

    from rdflib import RDF, Graph

    graph = Graph().parse(normative)
    record = {
        "elements": len(json.loads(full_json.read_text(encoding="utf-8"))),
        "triples": len(graph),
        "typed_subjects": len(set(graph.subjects(RDF.type, None))),
        "sha256": hashlib.sha256(normative.read_bytes()).hexdigest(),
        "model_files": files,
    }
    (OUTPUT / "normative.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record))


if __name__ == "__main__":
    main()
