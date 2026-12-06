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


def test_werkzeuge_werden_beim_start_mit_freigaben_verbunden(monkeypatch):
    from server import app as einstieg
    from server.freigaben import ablauf
    from server.werkzeuge import verzeichnis

    monkeypatch.setenv("DEMO_ANMELDUNG", "1")
    einstieg.starte_werkzeuge()
    assert verzeichnis.hole("vorlage") is not None
    assert ablauf._ausfuehrer is not None
    monkeypatch.delenv("DEMO_ANMELDUNG")
    einstieg.starte_werkzeuge()
    assert verzeichnis.hole("vorlage") is None
    ablauf.setze_ausfuehrer(None)
