from datetime import UTC, datetime

from fastapi.testclient import TestClient

from server.app import app
from server.archiv import ablage

GESPRAECH = [{"wer": "Du", "text": "Tim bekommt die Preisliste bis Freitag."}]


def kopf(web, email):
    return {"Authorization": f"Bearer {web.post('/anmelden', json={'email': email, 'passwort': 'ein-langes-passwort'}).json()['schluessel']}"}


def test_durchsuchen_nachlesen_loeschen(personen):
    web = TestClient(app)
    ich, fremd = kopf(web, "inhaber@nord.test"), kopf(web, "mitarbeiter@nord.test")
    nummer = ablage.speichere(personen["nord_inhaber"], "gespraech", GESPRAECH, datetime(2026, 11, 24, tzinfo=UTC))
    stand = web.get("/archiv", headers=ich).json()
    assert stand["aufheben_tage"] == 365 and [g["id"] for g in stand["gespraeche"]] == [str(nummer)]
    assert web.get("/archiv?suche=Preisliste", headers=fremd).json()["gespraeche"] == []
    assert web.get(f"/archiv/{nummer}", headers=fremd).status_code == 404
    assert web.get(f"/archiv/{nummer}", headers=ich).json()["eintraege"] == GESPRAECH
    assert web.delete(f"/archiv/{nummer}", headers=ich).json() == {"status": "geloescht"}
    assert web.delete(f"/archiv/{nummer}", headers=ich).status_code == 404
    assert web.delete("/archiv", headers=ich).json() == {"status": "geloescht", "anzahl": 0}
