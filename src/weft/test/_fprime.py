"""The F Prime ComCcsds stand-in's refs and source holons, as the demonstration pairs them.

``docs/outreach/openmbee-2027-proposal.md`` (Demonstration on F Prime pull
request 6174) states the pairing of each extraction with a ref.
"""

import shutil
import subprocess

import pytest

from weft.configuration import CONFIGURATION_FILE
from weft.holons import Intent
from weft.test._checkout import ROOT
from weft.test._model import FPRIME

FPRIME_BASE_COMMIT = "659059a23f926084db5d826b4342a9e156df8cd4"
FPRIME_CAPTURE_COMMIT = "59fe8e9fca405015b652983a3805d70608f6a534"
FPRIME_PATTERNS = ("models/fprime-comccsds/*.sysml", "spike/model/profile.sysml")
FPRIME_CONFIGURATION = "models/fprime-comccsds/weft.toml"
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


def clone(directory):
    """Return a clone of this checkout in ``directory``, with the F Prime model's base and
    capture commits tagged, ``main`` at the checkout's commit, and the checkout's F Prime
    configuration as the only file of its working tree and its index."""
    if shutil.which("git") is None:
        pytest.skip("git is not on the path")
    if not FPRIME.is_dir():
        pytest.skip(f"no F Prime model under {ROOT}")
    for found in ("HEAD", FPRIME_BASE_COMMIT, FPRIME_CAPTURE_COMMIT):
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
    "test-inventory-433db6e": "main",
}
FPRIME_INTENTS = [
    Intent(
        "verification-status",
        "https://example.org/weft/fprime-comccsds/intent/verification-status/shapes",
        ("test-inventory-433db6e", "test-results-fa2fe56"),
    ),
    Intent(
        "verification-task",
        "https://example.org/weft/fprime-comccsds/intent/verification-task/shapes",
        ("dictionary-fa2fe56", "test-inventory-fbdc473-fprime-capture"),
    ),
]
