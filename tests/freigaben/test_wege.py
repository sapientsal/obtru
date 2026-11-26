"""Der ganze Weg: Werkzeug aufrufen, Freigabe erscheint, Ja führt aus."""

import pytest
from fastapi.testclient import TestClient

from server.app import app


@pytest.fixture
def web(personen, mit_vorlage):
    return TestClient(app)


def kopf(web, email):
    antwort = web.post("/anmelden", json={"email": email, "passwort": "ein-langes-passwort"})
    return {"Authorization": f"Bearer {antwort.json()['schluessel']}"}


def test_ohne_ja_passiert_nichts_mit_ja_wird_ausgefuehrt(web):
    ich = kopf(web, "inhaber@nord.test")
    antrag = web.post("/werkzeuge/vorlage", json={"text": "Hallo Welt"}, headers=ich).json()
    assert antrag["status"] == "wartet_auf_freigabe"
    offen = web.get("/freigaben", headers=ich).json()
    assert [(f["titel"], f["status"]) for f in offen] == [("Probe-Nachricht: „Hallo Welt“", "offen")]
    fertig = web.post(f"/freigaben/{antrag['freigabe_id']}/ja", headers=ich).json()
    assert fertig["status"] == "ausgefuehrt" and fertig["ergebnis"] == {"gesendet": "Hallo Welt"}
    assert web.get("/freigaben", headers=ich).json() == []
    assert web.post(f"/freigaben/{antrag['freigabe_id']}/ja", headers=ich).status_code == 404
    aktionen = [e["aktion"] for e in web.get("/protokoll", headers=ich).json()]
    assert aktionen[:3] == ["ausgefuehrt", "freigegeben", "freigabe_beantragt"]


def test_andere_firma_und_kollegen_koennen_nicht_freigeben(web):
    ich = kopf(web, "mitarbeiter@nord.test")
    nummer = web.post("/werkzeuge/vorlage", json={"text": "x"}, headers=ich).json()["freigabe_id"]
    for fremd in ("inhaber@sued.test", "inhaber@nord.test"):
        anderer = kopf(web, fremd)
        assert web.get("/freigaben", headers=anderer).json() == []
        assert web.post(f"/freigaben/{nummer}/ja", headers=anderer).status_code == 404
    assert web.post(f"/freigaben/{nummer}/nein", headers=ich).json()["status"] == "abgelehnt"


def test_ohne_anmeldung_keine_freigaben(web):
    assert web.get("/freigaben").status_code == 401
