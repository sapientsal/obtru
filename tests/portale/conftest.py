import glob
import os

import pytest

from tests.portale.testportal import Portal

CHROMIUM = sorted(glob.glob("/opt/pw-browsers/chromium-*/chrome-linux*/chrome"))


@pytest.fixture(autouse=True)
def chromium(monkeypatch):
    if CHROMIUM and not os.environ.get("OBTRU_CHROMIUM"):
        monkeypatch.setenv("OBTRU_CHROMIUM", CHROMIUM[-1])


@pytest.fixture
def portal():
    nachbau = Portal()
    yield nachbau
    nachbau.schliesse()
