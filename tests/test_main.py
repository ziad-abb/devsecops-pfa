import os

os.environ["SKIP_DB_INIT"] = "1"

from main import app  # noqa: E402


def test_health():
    client = app.test_client()
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"
    assert "version" in response.get_json()


def test_create_note_rejects_empty_content():
    client = app.test_client()
    response = client.post("/api/notes", json={})
    assert response.status_code == 400


def test_security_headers_present():
    client = app.test_client()
    response = client.get("/health")
    assert "default-src 'self'" in response.headers["Content-Security-Policy"]
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
