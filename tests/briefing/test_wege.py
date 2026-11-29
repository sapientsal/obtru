import pytest
from fastapi.testclient import TestClient

from server.app import app
from server.briefing import quellen, wege
from server.briefing.quellen import Teil


@pytest.fixture
def web(personen):
    wege._zuletzt.clear()
    return TestClient(app)


def kopf(web, email):
    antwort = web.post("/anmelden", json={"email": email, "passwort": "ein-langes-passwort"})
    return {"Authorization": f"Bearer {antwort.json()['schluessel']}"}


def test_ansehen_gehoert_und_neu(web, monkeypatch):
    monkeypatch.setattr("server.briefing.erstellen.grenze_erreicht", lambda firma, art: True)       # ohne KI: aus der Vorlage
    ich, anderer = kopf(web, "inhaber@nord.test"), kopf(web, "mitarbeiter@nord.test")
    assert web.get("/briefing").status_code == 401
    assert web.post("/briefing/gehoert", headers=ich).status_code == 404                        # noch keines da
    briefing = web.get("/briefing", headers=ich).json()
    assert "Heute ist es ruhig" in briefing["text"] and briefing["gehoert_am"] is None
    assert web.post("/briefing/gehoert", headers=ich).json() == {"status": "gehoert"}
    assert web.get("/briefing", headers=ich).json()["gehoert_am"]
    assert web.get("/briefing", headers=anderer).json()["gehoert_am"] is None
    quellen.registriere_quelle("a", "Aufgaben", 10, lambda konto: Teil(["Heute fällig: König nachfassen."]))
    neu = web.post("/briefing/neu", headers=ich).json()
    assert neu["text"].endswith("Heute fällig: König nachfassen.") and neu["gehoert_am"] is None
    assert web.post("/briefing/neu", headers=ich).status_code == 429
