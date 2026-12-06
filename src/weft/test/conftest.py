"""Fixtures for tests that run sysml-toolkit's bindings over the repository's models.

The tests that use them skip without the bindings or the standard library.
"""

import os
from pathlib import Path

import pytest

from weft import profile
from weft.configuration import CONFIGURATION_FILE, read_configuration
from weft.normative import derive
from weft.test._checkout import ROOT
from weft.test._model import (
    BUILT_LIBRARY,
    CORPUS,
    FPRIME,
    LIBRARY_VARIABLE,
    MODEL,
    fprime_sources,
    model_sources,
)


@pytest.fixture(scope="session")
def library():
    pytest.importorskip("sysmlv2")
    configured = os.environ.get(LIBRARY_VARIABLE)
    if configured:
        if not Path(configured).is_dir():
            pytest.fail(f"{LIBRARY_VARIABLE}={configured} is not a directory")
        return Path(configured)
    if not BUILT_LIBRARY.is_dir():
        pytest.skip(f"no standard library: set {LIBRARY_VARIABLE} or run scripts/build_toolkit.py")
    return BUILT_LIBRARY


@pytest.fixture(scope="session")
def configuration():
    return read_configuration(MODEL / CONFIGURATION_FILE)


@pytest.fixture(scope="session")
def model_elements(library):
    from weft.toolkit import full_json

    return full_json(MODEL, model_sources(MODEL), library)


@pytest.fixture(scope="session")
def model_graph(model_elements, configuration):
    return derive(model_elements, configuration)


@pytest.fixture(scope="session")
def fprime_configuration():
    if not FPRIME.is_dir():
        pytest.skip(f"no F Prime model under {ROOT}")
    return read_configuration(FPRIME / CONFIGURATION_FILE)


@pytest.fixture(scope="session")
def fprime_elements(library, fprime_configuration):
    from weft.toolkit import full_json

    return full_json(ROOT, fprime_sources(), library)


@pytest.fixture(scope="session")
def fprime_graph(fprime_elements, fprime_configuration):
    return derive(fprime_elements, fprime_configuration)


DERIVED_MODELS = {
    "pump-system": ("model_elements", "model_graph", "configuration"),
    "fprime-comccsds": ("fprime_elements", "fprime_graph", "fprime_configuration"),
}


@pytest.fixture(params=sorted(DERIVED_MODELS))
def derived_model(request):
    """Return the elements, graph, and configuration of each model the derivation runs on."""
    return tuple(request.getfixturevalue(name) for name in DERIVED_MODELS[request.param])


@pytest.fixture(scope="session")
def corpus_configuration():
    if not CORPUS.is_dir():
        pytest.skip(f"no corpus model under {ROOT}")
    return read_configuration(CORPUS / CONFIGURATION_FILE, profile.CONFIGURATION)


@pytest.fixture(scope="session")
def corpus_elements(library, corpus_configuration):
    from weft.toolkit import full_json

    return full_json(CORPUS, model_sources(CORPUS), library, [profile.source()])


@pytest.fixture(scope="session")
def corpus_graph(corpus_elements, corpus_configuration):
    return derive(corpus_elements, corpus_configuration)
