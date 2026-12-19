import os

os.environ["SKIP_DB_INIT"] = "1"

from main import app  # noqa: E402


def test_health():
    client = app.test_client()
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_create_note_rejects_empty_content():
    client = app.test_client()
    response = client.post("/api/notes", json={})
    assert response.status_code == 400
