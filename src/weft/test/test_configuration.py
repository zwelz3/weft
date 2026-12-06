"""Reading a project's Weft configuration (decision 0009)."""

import pytest

from weft.configuration import Configuration, ConfigurationError, read_configuration
from weft.test._checkout import needs_checkout
from weft.test._model import FPRIME, MODEL


def write(path, text):
    path.write_text(text, encoding="utf-8")
    return path


def test_the_stand_in_models_configuration_names_every_base():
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
