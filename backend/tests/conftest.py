import os

os.environ["TEMP_DIR"] = "/tmp/vibecheck-test"

import fakeredis
import pytest

from app.core.store import ScanStore


@pytest.fixture()
def store():
    return ScanStore(fakeredis.FakeRedis(decode_responses=True))


@pytest.fixture()
def project(tmp_path):
    """Write {relative path: text} into a folder and return its path."""
    def write(files: dict[str, str]) -> str:
        root = tmp_path / "project"
        for rel, text in files.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        return str(root)
    return write
