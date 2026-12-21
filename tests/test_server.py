import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
from fastapi.testclient import TestClient  # noqa: E402

from server.dev_server import create_app  # noqa: E402


@pytest.fixture()
def client():
    return TestClient(create_app(), base_url="http://localhost")


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["local_only"] is True


def test_thresholds_match_shared_file(client):
    assert client.get("/api/thresholds").json()["posture"]["shoulder_tilt_deg"]["good_max"] == 5


def test_serves_web_pages_and_modules_with_correct_types(client):
    assert client.get("/").status_code == 200
    assert "javascript" in client.get("/js/shared-config.js").headers["content-type"]
    assert client.get("/vendor/tasks-vision/wasm/vision_wasm_internal.wasm").headers["content-type"] == "application/wasm"


def test_camera_permission_header_present(client):
    assert "camera=(self)" in client.get("/api/health").headers["permissions-policy"]


def test_foreign_host_header_is_rejected():
    foreign = TestClient(create_app(), base_url="http://evil.example.com")
    assert foreign.get("/api/health").status_code == 400
