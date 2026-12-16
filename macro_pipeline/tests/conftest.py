"""Every test runs on a copy of the repository's data in a temp folder, with the
network disabled (MACRO_NET_MODE=offline), so tests never touch real files or hosts."""

import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_tmp = Path(tempfile.mkdtemp(prefix="macro-test-"))
shutil.copytree(ROOT / "data", _tmp / "data", ignore=shutil.ignore_patterns("cache"))
os.environ.update(
    MACRO_DATA_DIR=str(_tmp / "data"),
    MACRO_REPORT_DIR=str(_tmp / "reports"),
    MACRO_NET_MODE="offline",
    MACRO_NEWS_REFRESH_MIN="0",
)
os.environ.pop("MACRO_SCHEDULE_DAILY", None)
os.environ.pop("MACRO_API_TOKEN", None)
sys.path.insert(0, str(ROOT.parent))

import pytest  # noqa: E402


@pytest.fixture(scope="session")
def data_dir() -> Path:
    return _tmp / "data"


@pytest.fixture()
def client():
    from fastapi.testclient import TestClient

    from macro_pipeline.backend.app import create_app

    with TestClient(create_app()) as c:
        yield c
