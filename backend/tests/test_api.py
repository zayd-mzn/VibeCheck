import io
import uuid
import zipfile

import pytest
from fastapi.testclient import TestClient

from app.api import routes
from app.core.grading import summarize
from app.core.models import ScanResult, ScanStatus
from app.main import app


@pytest.fixture()
def client(store, monkeypatch, tmp_path):
    queued = []
    monkeypatch.setattr(routes.scan_github_task, "apply_async", lambda **kw: queued.append(kw))
    monkeypatch.setattr(routes.scan_zip_task, "apply_async", lambda **kw: queued.append(kw))
    monkeypatch.setattr(routes.settings, "temp_dir", str(tmp_path))
    app.dependency_overrides[routes.get_store] = lambda: store
    c = TestClient(app)
    c.queued = queued
    yield c
    app.dependency_overrides.clear()


def _result(scan_id):
    return ScanResult(scan_id=scan_id, repo_name="a/b", findings=[], summary=summarize([]),
                      languages=["C"], files_scanned=1, duration_seconds=1, grade="A")


def _zip_bytes():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("main.c", "int main(){}")
    return buf.getvalue()


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_meta_describes_the_server(client):
    meta = client.get("/api/meta").json()
    assert {"c", "cpp", "python"} <= {lang["id"] for lang in meta["languages"]}
    assert meta["steps"][0]["id"] == "fetching"
    assert meta["limits"]["max_size_mb"] > 0


def test_github_rejects_non_github(client):
    r = client.post("/api/scan/github", data={"url": "http://169.254.169.254/"})
    assert r.status_code == 400
    assert not client.queued


def test_github_queues(client):
    body = client.post("/api/scan/github", data={"url": "https://github.com/a/b"}).json()
    assert body["repo_name"] == "a/b"
    progress = client.get(f"/api/scan/{body['scan_id']}/progress").json()
    assert progress["status"] == "queued" and progress["repo_name"] == "a/b"
    assert client.get(f"/api/scan/{body['scan_id']}/result").status_code == 202


def test_token_stays_out_of_the_queue_and_is_single_use(client, store):
    r = client.post("/api/scan/github",
                    data={"url": "https://github.com/a/b", "token": "ghp_secret"})
    assert "ghp_secret" not in str(client.queued)
    assert store.take_token(r.json()["scan_id"]) == "ghp_secret"
    assert store.take_token(r.json()["scan_id"]) == ""


@pytest.mark.parametrize("scan_id,code", [("not-a-uuid", 422), (str(uuid.uuid4()), 404)])
def test_unknown_scan(client, scan_id, code):
    assert client.get(f"/api/scan/{scan_id}/progress").status_code == code


def test_failed_scan_reports_its_error(client, store):
    scan_id = str(uuid.uuid4())
    store.publish(scan_id, ScanStatus.ERROR, error="Too big")
    r = client.get(f"/api/scan/{scan_id}/result")
    assert (r.status_code, r.json()["detail"]) == (409, "Too big")


def test_zip_must_be_zip(client):
    r = client.post("/api/scan/zip", files={"file": ("a.zip", b"not a zip")})
    assert r.status_code == 400


def test_zip_queues_with_safe_name(client):
    r = client.post("/api/scan/zip", files={"file": ("../../My App.ZIP", _zip_bytes())})
    assert r.json()["repo_name"] == "My App"
    with zipfile.ZipFile(client.queued[0]["args"][1]) as zf:
        assert zf.namelist() == ["main.c"]


def test_zip_size_limit(client, monkeypatch):
    monkeypatch.setattr(routes.settings, "max_repo_size_mb", 0)
    r = client.post("/api/scan/zip", files={"file": ("a.zip", _zip_bytes())})
    assert r.status_code == 413


def test_share_extends_a_result(client, store):
    scan_id = str(uuid.uuid4())
    assert client.post(f"/api/scan/{scan_id}/share").status_code == 404
    store.save_result(_result(scan_id))
    assert client.post(f"/api/scan/{scan_id}/share").status_code == 200
    assert store.redis.ttl(f"vibecheck:result:{scan_id}") > 3600


def test_rate_limit(client, monkeypatch):
    monkeypatch.setattr(routes.settings, "scan_rate_limit_per_hour", 2)
    codes = [client.post("/api/scan/github", data={"url": "https://github.com/a/b"}).status_code
             for _ in range(3)]
    assert codes == [200, 200, 429]
