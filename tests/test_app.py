from fastapi.testclient import TestClient

from server.app import app, erlaubte_herkunft


def test_gesund_antwortet():
    antwort = TestClient(app).get("/gesund")
    assert antwort.status_code == 200
    assert antwort.json()["status"] == "ok"
    assert antwort.json()["datenbank"] in {"verbunden", "fehlt"}


def test_erlaubte_herkunft_aus_umgebung(monkeypatch):
    monkeypatch.setenv("ERLAUBTE_HERKUNFT", "https://a.de, https://b.de")
    assert erlaubte_herkunft() == ["https://a.de", "https://b.de"]
