"""The F Prime ComCcsds stand-in's refs and source holons.

``models/fprime-comccsds/weft.toml`` and the configuration at each tag's
commit pair each extraction with a ref, as the demonstration in
``docs/outreach/openmbee-2027-proposal.md`` pairs them.
"""

import csv
import shutil
import subprocess

import pytest

from weft.configuration import CONFIGURATION_FILE
from weft.test._checkout import ROOT
from weft.test._model import FPRIME

FPRIME_BASE_COMMIT = "d0263f6b3384bee50c075cdbe9bf1fb0f1c78f1f"
FPRIME_CAPTURE_COMMIT = "ddb32e50a9eb3e6d3bdd36fbb1250ba5d5bd2e5c"
FPRIME_MEASUREMENT_COMMIT = "687a4990e519ae3f5cb504b4e0738add02ddaf4a"
FPRIME_WITHHELD = "fprime-withheld"
"""The tag at the capture commit that no source pairs a dictionary or a test inventory with."""
FPRIME_PATTERNS = ("models/fprime-comccsds/*.sysml",)
FPRIME_CONFIGURATION = "models/fprime-comccsds/weft.toml"
SVC_COMQUEUE_013 = "https://example.org/weft/fprime-comccsds/requirement/SVC-COMQUEUE-013"
RESULTS_COMMIT = "fa2fe5654e386171111cc659cefaa13afd4e9e09"
DROP_COUNT_CHANNELS = {
    "ComCcsds.comQueue.comIngressDropped",
    "ComCcsds.comQueue.buffIngressDropped",
    "ComCcsds.comQueue.comManagedDropped",
    "ComCcsds.comQueue.buffManagedDropped",
}
TAGGED_TESTS = {
    "OffNominal.ComPacketAsyncIngressDrop",
    "OffNominal.BufferAsyncIngressDrop",
    "OffNominal.ConcurrentComAsyncIngressDrop",
    "OffNominal.FifoDropNewestAccounting",
    "OffNominal.FifoDropOldestAccounting",
}
VERIFICATION_CASE = "ComQueueVerification::comQueueUnitTests"
PARENT_INVENTORY = ROOT / "data" / "fprime-comccsds" / "at" / "fbdc473" / "trace" / "tests.csv"
MAIN_INVENTORY = ROOT / "data" / "fprime-comccsds" / "trace" / "tests.csv"
STRIPPED_INVENTORY = ROOT / "data" / "fprime-comccsds" / "stripped" / "trace" / "tests.csv"
PAIRED_INVENTORY = {
    "fprime-base": PARENT_INVENTORY,
    "fprime-capture": PARENT_INVENTORY,
    "fprime-withheld": PARENT_INVENTORY,
    "fprime-measurement": STRIPPED_INVENTORY,
    "main": MAIN_INVENTORY,
}
GIT_IDENTITY = (
    "-c",
    "user.name=Weft tests",
    "-c",
    "user.email=tests@example.org",
    "-c",
    "commit.gpgsign=false",
    "-c",
    "tag.gpgsign=false",
)


def git(directory, *arguments):
    completed = subprocess.run(
        ["git", "-C", str(directory), *GIT_IDENTITY, *arguments],
        capture_output=True,
        check=True,
    )
    return completed.stdout.decode("utf-8").strip()


def inventory_tests(path):
    """Return the test identifiers of the test inventory table at ``path``."""
    with path.open(encoding="utf-8", newline="") as file:
        return {row["test"] for row in csv.DictReader(file)}


def clone(directory):
    """Return a clone of this checkout in ``directory``, with the F Prime model's base,
    capture, and measurement commits tagged, the capture commit tagged ``fprime-withheld`` as
    well, ``main`` at the checkout's commit, and the checkout's F Prime configuration as the
    only file of its working tree and its index."""
    if shutil.which("git") is None:
        pytest.skip("git is not on the path")
    if not FPRIME.is_dir():
        pytest.skip(f"no F Prime model under {ROOT}")
    for found in ("HEAD", FPRIME_BASE_COMMIT, FPRIME_CAPTURE_COMMIT, FPRIME_MEASUREMENT_COMMIT):
        absent = subprocess.run(
            ["git", "-C", str(ROOT), "cat-file", "-e", f"{found}^{{commit}}"],
            capture_output=True,
            check=False,
        )
        if absent.returncode:
            pytest.skip(f"commit {found} is not in this checkout's history")
    clone = directory / "clone"
    subprocess.run(
        ["git", "clone", "-q", "--no-checkout", "--shared", str(ROOT), str(clone)],
        capture_output=True,
        check=True,
    )
    git(clone, "tag", "-f", "fprime-base", FPRIME_BASE_COMMIT)
    git(clone, "tag", "-f", "fprime-capture", FPRIME_CAPTURE_COMMIT)
    git(clone, "tag", "-f", FPRIME_WITHHELD, FPRIME_CAPTURE_COMMIT)
    git(clone, "tag", "-f", "fprime-measurement", FPRIME_MEASUREMENT_COMMIT)
    git(clone, "update-ref", "refs/heads/main", git(ROOT, "rev-parse", "HEAD"))
    (clone / FPRIME_CONFIGURATION).parent.mkdir(parents=True)
    shutil.copyfile(FPRIME / CONFIGURATION_FILE, clone / FPRIME_CONFIGURATION)
    git(clone, "add", FPRIME_CONFIGURATION)
    return clone


FPRIME_PAIRING = {
    "dictionary-fbdc473": "fprime-base",
    "test-inventory-fbdc473": "fprime-base",
    "dictionary-fa2fe56": "fprime-capture",
    "test-inventory-fbdc473-fprime-capture": "fprime-capture",
    "dictionary-fprime-measurement": "fprime-measurement",
    "test-inventory-fprime-measurement": "fprime-measurement",
    "test-inventory-433db6e": "main",
}
