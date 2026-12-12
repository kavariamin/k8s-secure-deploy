from fastapi.testclient import TestClient

from app.main import SECURITY_HEADERS, app

client = TestClient(app)


def test_probes():
    assert client.get("/healthz").json() == {"status": "ok"}
    assert client.get("/readyz").json()["status"] == "ready"


def test_crud_roundtrip():
    created = client.post("/api/notes", json={"title": "hello", "body": "world"})
    assert created.status_code == 201
    nid = created.json()["id"]
    assert client.get(f"/api/notes/{nid}").json()["title"] == "hello"
    assert client.delete(f"/api/notes/{nid}").status_code == 204
    assert client.get(f"/api/notes/{nid}").status_code == 404


def test_input_validation_rejects_oversized_and_empty():
    assert client.post("/api/notes", json={"title": ""}).status_code == 422
    assert client.post("/api/notes", json={"title": "x" * 500}).status_code == 422


def test_security_headers_present_and_server_hidden():
    r = client.get("/healthz")
    for k, v in SECURITY_HEADERS.items():
        assert r.headers[k] == v
    assert "server" not in r.headers


def test_docs_disabled_in_production():
    assert client.get("/docs").status_code == 404
