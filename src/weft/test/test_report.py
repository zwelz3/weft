"""The traceability matrix, the gap analysis, and the comparison of two refs
(docs/SPEC.md R8.1 and R8.2)."""

import argparse
import json
import re
import shutil
from pathlib import Path

import pytest

from weft import profile, report
from weft.cli import main, source_option
from weft.configuration import CONFIGURATION_FILE, RecordedRef, read_configuration
from weft.normative import derive, element_iris
from weft.projection import project
from weft.report import (
    COLUMNS,
    GAP_KINDS,
    as_data,
    compare,
    gaps,
    matrix,
    render_comparison,
    render_report,
    report_queries,
)
from weft.test._checkout import ROOT, needs_checkout
from weft.test._fprime import DROP_COUNT_CHANNELS, TAGGED_TESTS, git
from weft.test._model import model_sources

GAPS = Path(__file__).parent / "data" / "gaps"
EXPECTED_COLUMNS = re.compile(r"^# Expected columns: (.+)$", re.MULTILINE)
THREAD_QUERIES = ROOT / "queries"
SVC_COMQUEUE_013 = "SVC-COMQUEUE-013"
FIXTURE_GAPS = {
    "unsatisfied": {"GAP-3"},
    "unverified": {"GAP-4"},
    "untracked": {"GAP-5"},
    "unconcerned-component": {"CMP-3"},
    "derived-without-original": {"GAP-7"},
    "violated-claim": {"GAP-1 by CMP-2"},
}
FIXTURE_METHODS = {
    "GAP-1": ("test",),
    "GAP-2": ("analyze",),
    "GAP-3": ("inspect",),
    "GAP-4": ("demo",),
    "GAP-5": ("test",),
    "GAP-6": ("test",),
    "GAP-7": ("test",),
}


@pytest.fixture(scope="module")
def fixture_graph(library):
    configuration = read_configuration(GAPS / CONFIGURATION_FILE, profile.CONFIGURATION)
    from weft.toolkit import export

    exported = export(GAPS, model_sources(GAPS), library, [profile.source()])
    normative = derive(exported.elements, configuration)
    projection = project(
        normative,
        exported.verdicts,
        element_iris(exported.elements, configuration),
        configuration.project_base(),
    )
    return normative + projection.graph


@pytest.fixture(scope="module")
def fprime_reports(fprime_holons):
    configuration, _, dataset, _ = fprime_holons
    base = configuration.project_base()
    return {ref.name: report.report(dataset, base, ref) for ref in configuration.refs}


def row_of(rows, short_name):
    (row,) = [row for row in rows if row.requirement.label == short_name]
    return row


def by_kind(found):
    entries: dict[str, set[str]] = {kind.name: set() for kind in GAP_KINDS}
    for gap in found:
        entries[gap.kind].add(report.gap_text(gap))
    return entries


@needs_checkout
def test_svc_comqueue_013s_row_lists_its_satisfying_component_and_its_five_tests(fprime_reports):
    row = row_of(fprime_reports["main"].rows, SVC_COMQUEUE_013)
    assert [claim.element.label for claim in row.satisfied_by] == ["ComCcsds.comQueue"]
    assert {link.target.label for link in row.tests} == TAGGED_TESTS
    assert {link.basis for link in row.tests} == {"tag"}
    assert row.methods == ("test",)


@needs_checkout
def test_the_captured_ref_shows_svc_comqueue_013_with_method_test_and_no_traced_test(
    fprime_reports,
):
    captured = fprime_reports["fprime-capture"]
    row = row_of(captured.rows, SVC_COMQUEUE_013)
    assert row.methods == ("test",)
    assert row.tests == ()
    assert [claim.element.label for claim in row.satisfied_by] == ["ComCcsds.comQueue"]
    assert DROP_COUNT_CHANNELS <= {entry.entry.label for entry in row.dictionary}
    assert captured.sources == ("dictionary-fa2fe56", "test-inventory-fbdc473-fprime-capture")
    rendered = render_report(captured)
    (line,) = [line for line in rendered.splitlines() if line.startswith(f"| {SVC_COMQUEUE_013} ")]
    assert "| test |" in line and "ComCcsds.comQueue (undecided)" in line


@needs_checkout
def test_the_base_ref_has_no_row_for_svc_comqueue_013(fprime_reports):
    base = fprime_reports["fprime-base"]
    assert SVC_COMQUEUE_013 not in {row.requirement.label for row in base.rows}
    assert all(not row.tests for row in base.rows)
    assert all(row.methods for row in base.rows)


@needs_checkout
def test_svc_comqueue_013_is_new_between_the_base_and_the_captured_ref(fprime_reports):
    comparison = compare(fprime_reports["fprime-base"], fprime_reports["fprime-capture"])
    assert [row.requirement.label for row in comparison.added] == [SVC_COMQUEUE_013]
    assert comparison.removed == ()
    assert comparison.closed == ()
    assert {gap.subject.label for gap in comparison.opened} == {SVC_COMQUEUE_013}
    for changed in comparison.changed:
        assert [change.column for change in changed.changes] == ["dictionary"]
        assert {value.split(" ")[0] for value in changed.changes[0].added} == DROP_COUNT_CHANNELS
        assert changed.changes[0].removed == ()
    rendered = render_comparison(comparison)
    assert f"| new | {SVC_COMQUEUE_013} | |" in rendered.splitlines()


@needs_checkout
def test_a_ref_compared_with_itself_has_no_difference(fprime_reports):
    captured = fprime_reports["fprime-capture"]
    comparison = compare(captured, captured)
    assert comparison[2:] == ((), (), (), (), ())


@needs_checkout
def test_a_ref_the_model_holon_does_not_record_is_refused(fprime_holons):
    configuration, _, dataset, _ = fprime_holons
    with pytest.raises(ValueError, match="refs/tags/unrecorded"):
        report.report(dataset, configuration.project_base(), RecordedRef("tag", "unrecorded"))
    with pytest.raises(ValueError, match="no model holon"):
        report.report(dataset, "https://example.org/other/", RecordedRef("branch", "main"))


def test_each_gap_of_the_fixture_appears_under_its_kind_and_no_other_entry(fixture_graph):
    assert by_kind(gaps(fixture_graph)) == FIXTURE_GAPS
    rendered = render_report(
        report.Report("refs/heads/main", "0" * 40, (), matrix(fixture_graph), gaps(fixture_graph))
    )
    lines = rendered.splitlines()
    for kind in GAP_KINDS:
        (expected,) = FIXTURE_GAPS[kind.name]
        assert f"| {kind.title} | 1 | {expected} |" in lines


def test_the_fixtures_rows_carry_each_column(fixture_graph):
    rows = matrix(fixture_graph)
    assert {row.requirement.label: row.methods for row in rows} == FIXTURE_METHODS
    first = row_of(rows, "GAP-1")
    assert first.name == "pumpMass"
    assert [derived.label for derived in first.derived] == ["GAP-6"]
    assert [parent.label for parent in row_of(rows, "GAP-2").parents] == ["GAP-1"]
    assert {(claim.element.label, claim.verdict) for claim in first.satisfied_by} == {
        ("CMP-1", "satisfied"),
        ("CMP-2", "violated"),
    }
    assert [case.label for case in first.verification_cases] == ["VER-1"]
    assert [link.basis for link in first.issues] == ["trackedBy"]
    assert [link.basis for link in first.commits] == ["implementedBy"]
    assert [link.basis for link in first.tests] == ["validatedBy"]
    assert first.issues[0].target.iri == "https://example.org/weft/gap-fixture/issue/1"


@needs_checkout
def test_the_repositorys_models_use_every_column_and_every_gap_kind(fixture_graph, fprime_reports):
    rows = [*matrix(fixture_graph), *fprime_reports["main"].rows]
    rows += fprime_reports["fprime-capture"].rows
    unused = {column for column in COLUMNS if not any(getattr(row, column) for row in rows)}
    assert unused == set()
    bases = {link.basis for row in rows for link in (*row.issues, *row.commits, *row.tests)}
    assert bases == {"trackedBy", "implementedBy", "validatedBy", "tag"}
    assert {gap.kind for gap in gaps(fixture_graph)} == {kind.name for kind in GAP_KINDS}


@needs_checkout
def test_the_package_carries_the_thread_queries_unchanged():
    for path in sorted(THREAD_QUERIES.glob("*.rq")):
        shipped = report.QUERIES / path.name
        assert shipped.read_text(encoding="utf-8") == path.read_text(encoding="utf-8"), path.name


def test_every_report_query_selects_the_columns_its_header_states(fixture_graph):
    for path in report_queries():
        text = path.read_text(encoding="utf-8")
        stated = EXPECTED_COLUMNS.search(text)
        assert stated, path.name
        result = fixture_graph.query(text)
        assert [f"?{variable}" for variable in result.vars or []] == stated[1].split(), path.name


def test_every_gap_kind_has_a_query_of_its_own():
    queries = {path.name for path in report_queries()}
    assert {kind.query for kind in GAP_KINDS} <= queries
    assert len({kind.name for kind in GAP_KINDS}) == len(GAP_KINDS)


def test_a_report_and_a_comparison_serialize_as_json(fixture_graph):
    rows, found = matrix(fixture_graph), gaps(fixture_graph)
    first = report.Report("refs/tags/v1", "a" * 40, ("tests-v1",), rows[:1], found[:1])
    second = report.Report("refs/heads/main", "b" * 40, (), rows, found)
    data = json.loads(json.dumps(as_data(compare(first, second))))
    assert [row["requirement"]["label"] for row in data["added"]] == [
        row.requirement.label for row in rows[1:]
    ]
    assert data["base"]["rows"][0]["requirement"] == {
        "iri": rows[0].requirement.iri,
        "label": rows[0].requirement.label,
    }


def gap_repository(tmp_path):
    if shutil.which("git") is None:
        pytest.skip("git is not on the path")
    directory = tmp_path / "gaps"
    shutil.copytree(GAPS, directory)
    with (directory / CONFIGURATION_FILE).open("a", encoding="utf-8") as configuration:
        configuration.write("\n[branch.main]\ncurrent = true\n")
    text = (directory / CONFIGURATION_FILE).read_text(encoding="utf-8")
    (directory / CONFIGURATION_FILE).write_text(
        text.replace("[project]\n", '[project]\nrepository = "https://example.org/gaps.git"\n'),
        encoding="utf-8",
    )
    git(directory, "init", "-q")
    git(directory, "symbolic-ref", "HEAD", "refs/heads/main")
    git(directory, "add", ".")
    git(directory, "commit", "-q", "-m", "Gap fixture")
    return directory


def report_arguments(directory, library, *more):
    return [
        "report",
        "main",
        "--configuration",
        str(directory / CONFIGURATION_FILE),
        "--root",
        str(directory),
        "--sources",
        "*.sysml",
        "--library",
        str(library),
        "--profile",
        *more,
    ]


def test_weft_report_renders_a_ref_and_its_comparison(library, tmp_path, capsys):
    directory = gap_repository(tmp_path)
    assert main(report_arguments(directory, library, "--compare", "refs/heads/main")) == 0
    output = capsys.readouterr().out
    assert output.startswith("# Traceability of refs/heads/main\n")
    assert "# Comparison of refs/heads/main with refs/heads/main" in output
    for kind in GAP_KINDS:
        (expected,) = FIXTURE_GAPS[kind.name]
        assert f"| {kind.title} | 1 | {expected} |" in output.splitlines()


def test_weft_report_writes_json(library, tmp_path, capsys):
    directory = gap_repository(tmp_path)
    assert main(report_arguments(directory, library, "--json")) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["report"]["ref"] == "refs/heads/main"
    assert {gap["kind"] for gap in data["report"]["gaps"]} == set(FIXTURE_GAPS)


def test_weft_report_fails_on_a_ref_that_is_not_recorded(library, tmp_path, capsys):
    directory = gap_repository(tmp_path)
    arguments = report_arguments(directory, library)
    arguments[1] = "unrecorded"
    assert main(arguments) == 1
    assert "'unrecorded' is not a recorded ref" in capsys.readouterr().err


def test_weft_report_reads_a_source_holon_paired_with_a_ref(library, tmp_path, capsys):
    directory = gap_repository(tmp_path)
    inventory = tmp_path / "tests.csv"
    inventory.write_text("test,requirements\npump.test_margin,GAP-2;NO-SUCH\n", encoding="utf-8")
    option = f"inventory={inventory}@main"
    assert main(report_arguments(directory, library, "--test-inventory", option)) == 0
    captured = capsys.readouterr()
    assert "Source holons: inventory." in captured.out
    (line,) = [line for line in captured.out.splitlines() if line.startswith("| GAP-2 ")]
    assert "pump.test_margin (tag)" in line
    assert "the key 'NO-SUCH' of " in captured.err


def test_a_source_option_is_a_name_a_path_and_a_ref():
    assert source_option("tests=data/a@b.csv@refs/tags/v1") == (
        "tests",
        Path("data/a@b.csv"),
        "refs/tags/v1",
    )
    for value in ("tests", "tests=data.csv", "=data.csv@main", "tests=@main"):
        with pytest.raises(argparse.ArgumentTypeError):
            source_option(value)


def test_weft_report_fails_on_two_source_holons_with_one_name(library, tmp_path, capsys):
    directory = gap_repository(tmp_path)
    inventory = tmp_path / "tests.csv"
    inventory.write_text("test,requirements\npump.test_margin,GAP-2\n", encoding="utf-8")
    option = f"inventory={inventory}@main"
    arguments = report_arguments(
        directory, library, "--test-inventory", option, "--test-inventory", option
    )
    assert main(arguments) == 1
    assert "two source holons are named 'inventory'" in capsys.readouterr().err
