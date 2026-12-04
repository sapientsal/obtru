from fastapi.testclient import TestClient

from server.agenten import ablage
from server.app import app


def kopf(web, email):
    return {"Authorization": f"Bearer {web.post('/anmelden', json={'email': email, 'passwort': 'ein-langes-passwort'}).json()['schluessel']}"}


def test_agenten_uebersicht(personen):
    web = TestClient(app)
    ich = kopf(web, "inhaber@nord.test")
    leer = web.get("/agenten", headers=ich).json()
    assert [a["id"] for a in leer["agenten"]] == ["post", "browser", "schreib", "recherche"] and not leer["arbeitet"]
    chef = personen["nord_inhaber"]
    fertig = ablage.beginne(chef, "post", "Mails senden")
    ablage.beende(chef, fertig, "26 gesendet.")
    ablage.beginne(chef, "browser", "Händler lesen")
    stand = web.get("/agenten", headers=ich).json()
    post, browser = stand["agenten"][0], stand["agenten"][1]
    assert stand["arbeitet"] and browser["laeuft"][0]["aufgabe"] == "Händler lesen" and post["zuletzt"][0]["ergebnis"] == "26 gesendet."
    assert web.get("/agenten", headers=kopf(web, "mitarbeiter@nord.test")).json()["arbeitet"] is False
    assert web.get("/agenten").status_code == 401
