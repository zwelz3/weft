"""Reading a project's Weft configuration (decision 0009)."""

import pytest

from weft.configuration import (
    Configuration,
    ConfigurationError,
    RecordedRef,
    read_configuration,
)
from weft.test._checkout import needs_checkout
from weft.test._model import FPRIME, MODEL


def write(path, text):
    path.write_text(text, encoding="utf-8")
    return path


def test_the_pump_models_configuration_names_every_base():
    configuration = read_configuration(MODEL / "weft.toml")
    assert configuration.project_base() == "https://example.org/pump-system/"
    assert set(configuration.library_bases) == {"PumpLibrary", "StandInProfile"}


@needs_checkout
def test_the_fprime_models_configuration_names_every_base():
    configuration = read_configuration(FPRIME / "weft.toml")
    assert configuration.project_base() == "https://example.org/weft/fprime-comccsds/"
    assert configuration.library_bases == {
        "FprimeDictionary": "https://example.org/weft/fprime-dictionary/",
        "Fw": "https://example.org/weft/fprime-fw/",
        "Svc": "https://example.org/weft/fprime-svc/",
        "Svc::Ccsds": "https://example.org/weft/fprime-svc-ccsds/",
        "StandInProfile": "https://example.org/weft/stand-in-profile/",
    }


def test_a_library_packages_file_combines_with_the_projects(tmp_path):
    project = write(tmp_path / "weft.toml", '[project]\nbase = "https://example.org/p/"\n')
    library = write(
        tmp_path / "library.toml", '[library-package."A::B"]\nbase = "https://example.org/b#"\n'
    )
    configuration = read_configuration(project, library)
    assert configuration == Configuration(
        "https://example.org/p/", {"A::B": "https://example.org/b#"}
    )


def test_with_no_file_no_base_is_configured():
    with pytest.raises(ConfigurationError, match=r"^project\.base is not set"):
        read_configuration().project_base()
    with pytest.raises(ConfigurationError, match=r'^library-package\."A"\.base is not set'):
        read_configuration().library_base("A")


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ('[project]\nbase = "pump-system/"\n', "must be an absolute IRI"),
        ('[project]\nbase = "C:/models/"\n', "must be an absolute IRI"),
        ('[project]\nbase = "https:/"\n', "must be an absolute IRI"),
        ('[project]\nbase = "https://example.org/<x>/"\n', "must be an absolute IRI"),
        ('[project]\nbase = "https://example.org/a b/"\n', "must be an absolute IRI"),
        ('[project]\nbase = "https://example.org/p"\n', "ending in '/' or '#'"),
        ("[project]\n", r"project\.base is not set"),
        (
            '[project]\nbase = "https://example.org/p/"\n'
            'requirement_mint_pattern = "{base}requirement/{short_name}"\n',
            r"unknown keys \['requirement_mint_pattern'\]",
        ),
        ('[pump-system]\nbase = "https://example.org/p/"\n', r"unknown tables \['pump-system'\]"),
        ("[project\n", "Expected"),
    ],
)
def test_a_malformed_file_is_refused(tmp_path, text, message):
    with pytest.raises(ConfigurationError, match=message):
        read_configuration(write(tmp_path / "weft.toml", text))


def test_two_project_bases_are_refused(tmp_path):
    first = write(tmp_path / "a.toml", '[project]\nbase = "https://example.org/a/"\n')
    second = write(tmp_path / "b.toml", '[project]\nbase = "https://example.org/b/"\n')
    with pytest.raises(ConfigurationError, match="set in another file"):
        read_configuration(first, second)


def test_two_bases_for_one_library_package_are_refused(tmp_path):
    first = write(tmp_path / "a.toml", '[library-package.L]\nbase = "https://example.org/a/"\n')
    second = write(tmp_path / "b.toml", '[library-package.L]\nbase = "https://example.org/b/"\n')
    with pytest.raises(ConfigurationError, match="differs from its value in another file"):
        read_configuration(first, second)


def test_a_key_kind_names_the_base_its_keys_resolve_under(tmp_path):
    path = write(tmp_path / "weft.toml", '[key-kind.issue]\nbase = "https://example.org/i/"\n')
    assert read_configuration(path).key_base("issue") == "https://example.org/i/"


def test_an_unconfigured_key_kind_names_the_setting():
    with pytest.raises(ConfigurationError, match=r'^key-kind\."jira"\.base is not set'):
        read_configuration().key_base("jira")


@pytest.mark.parametrize("kind", ['"1st"', '"a:b"', '"a b"'])
def test_a_key_kind_outside_the_name_pattern_is_refused(tmp_path, kind):
    path = write(tmp_path / "weft.toml", f'[key-kind.{kind}]\nbase = "https://example.org/i/"\n')
    with pytest.raises(ConfigurationError, match="do not match"):
        read_configuration(path)


def test_two_bases_for_one_key_kind_are_refused(tmp_path):
    first = write(tmp_path / "a.toml", '[key-kind.issue]\nbase = "https://example.org/a/"\n')
    second = write(tmp_path / "b.toml", '[key-kind.issue]\nbase = "https://example.org/b/"\n')
    with pytest.raises(ConfigurationError, match=r'key-kind\."issue"\.base differs'):
        read_configuration(first, second)


HASH = "0123456789abcdef0123456789abcdef01234567"
PROJECT = '[project]\nbase = "https://example.org/p/"\n'


def test_a_project_records_its_repository_branches_and_baseline_tags(tmp_path):
    path = write(
        tmp_path / "weft.toml",
        '[project]\nbase = "https://example.org/p/"\nrepository = "https://example.org/p.git"\n'
        f'[branch.main]\ncurrent = true\n[branch."feature/x"]\n[tag.v1]\ncommit = "{HASH}"\n',
    )
    configuration = read_configuration(path)
    assert configuration.repository_iri() == "https://example.org/p.git"
    assert configuration.refs == (
        RecordedRef("branch", "feature/x"),
        RecordedRef("branch", "main", current=True),
        RecordedRef("tag", "v1", HASH),
    )
    assert configuration.current_ref().full_name == "refs/heads/main"
    assert [ref.full_name for ref in configuration.refs][2] == "refs/tags/v1"


def test_an_unset_repository_and_no_recorded_ref_name_what_is_missing():
    with pytest.raises(ConfigurationError, match=r"^project\.repository is not set"):
        read_configuration().repository_iri()
    with pytest.raises(ConfigurationError, match="no branch or tag table records a ref"):
        read_configuration().current_ref()


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (f"{PROJECT}[tag.v1]\ncurrent = true\n", r'tag\."v1"\.commit must be the full'),
        (f'{PROJECT}[tag.v1]\ncommit = "0123abc"\ncurrent = true\n', r'tag\."v1"\.commit'),
        (f'{PROJECT}[tag.v1]\ncommit = "{HASH.upper()}"\ncurrent = true\n', r"tag\."),
        (
            f'{PROJECT}[branch.main]\ncommit = "{HASH}"\ncurrent = true\n',
            r"branch\.\"main\" has unknown keys \['commit'\]",
        ),
        (
            f'{PROJECT}[branch.main]\ncurrent = "yes"\n',
            r'branch\."main"\.current must be a boolean',
        ),
        (f"{PROJECT}[branch.main]\n[branch.next]\n", "marked by: none"),
        (
            f"{PROJECT}[branch.main]\ncurrent = true\n"
            f'[tag.v1]\ncommit = "{HASH}"\ncurrent = true\n',
            r'marked by: branch\."main"\.current, tag\."v1"\.current',
        ),
        (f"branch = 1\n{PROJECT}", "branch must be a table"),
        (f"{PROJECT}[branch]\nmain = 1\n", r'branch\."main" must be a table'),
        (
            '[project]\nbase = "https://example.org/p/"\nrepository = "p.git"\n',
            r"project\.repository must be an absolute IRI",
        ),
        ("[branch.main]\ncurrent = true\n", "belong in the file that holds the project table"),
    ],
)
def test_a_malformed_ref_or_repository_is_refused(tmp_path, text, message):
    with pytest.raises(ConfigurationError, match=message):
        read_configuration(write(tmp_path / "weft.toml", text))
