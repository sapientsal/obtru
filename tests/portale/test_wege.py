import uuid

import pytest
from fastapi.testclient import TestClient

from server.app import app
from server.kern import tresor
from server.portale import ablage, ablauf


@pytest.fixture
def web(personen, monkeypatch):
    monkeypatch.setenv("OBTRU_TRESOR_SCHLUESSEL", tresor.neuer_schluessel())
    monkeypatch.setattr(ablauf, "pruefe_adresse", lambda adresse: adresse)
    return TestClient(app)


def kopf(web, email):
    antwort = web.post("/anmelden", json={"email": email, "passwort": "ein-langes-passwort"})
    return {"Authorization": f"Bearer {antwort.json()['schluessel']}"}


def test_anmelden_fragen_abmelden(web, personen, portal, monkeypatch):
    ich, chef = kopf(web, "inhaber@nord.test"), personen["nord_inhaber"]
    stand = web.get("/portale", headers=ich).json()
    assert [(p["id"], p["verbunden"], p["freigeschaltet"]) for p in stand["portale"]] == [("accountable", False, True), ("crm", False, True)]
    assert web.post("/portale/gibts/anmelden", json={"adresse": "x", "benutzer": "a", "passwort": "b"}, headers=ich).status_code == 404
    falsch = web.post("/portale/crm/anmelden", json={"adresse": f"{portal.adresse}/login", "benutzer": "salem@unfold.test", "passwort": "falsch"}, headers=ich)
    assert falsch.status_code == 422 and "Falsches Passwort" in falsch.json()["detail"]
    assert web.get("/portale/crm/fehlbild", headers=ich).content[:2] == b"\xff\xd8"
    assert web.get("/portale/crm/fehlbild", headers=kopf(web, "mitarbeiter@nord.test")).status_code == 404
    assert web.post("/portale/crm/anmelden", json={"adresse": "x"}, headers=ich).status_code == 422
    assert web.post("/portale/crm/anmelden", json={"adresse": f"{portal.adresse}/login", "benutzer": "salem@unfold.test", "passwort": "richtig"},
                    headers=ich).json() == {"status": "verbunden"}
    crm = web.get("/portale", headers=ich).json()["portale"][1]
    assert (crm["verbunden"], crm["email"], crm["status"]) == (True, "salem@unfold.test", "verbunden")

    gefragt = []
    monkeypatch.setattr(ablauf, "frage", lambda konto, portal, frage, danach=None: gefragt.append((portal.id, frage)) or uuid.uuid4())
    assert web.post("/portale/crm/fragen", json={"frage": " "}, headers=ich).status_code == 422
    assert web.post("/portale/crm/fragen", json={"frage": "Verträge gestern?"}, headers=ich).status_code == 201 and gefragt == [("crm", "Verträge gestern?")]

    nummer = ablage.lege_anfrage_an(chef, "crm", "Verträge gestern?")
    ablauf._bilder[nummer] = b"\xff\xd8bild"
    assert web.get(f"/portale/anfragen/{nummer}/bild", headers=ich).content == b"\xff\xd8bild"
    assert web.get(f"/portale/anfragen/{nummer}/bild", headers=kopf(web, "mitarbeiter@nord.test")).status_code == 404
    assert web.get(f"/portale/anfragen/{uuid.uuid4()}/bild", headers=ich).status_code == 404
    assert web.get("/portale", headers=ich).json()["anfragen"][0]["frage"] == "Verträge gestern?"

    assert web.delete("/portale/crm", headers=ich).json() == {"status": "abgemeldet"}
    assert web.delete("/portale/crm", headers=ich).status_code == 404


def test_fragen_ohne_verbindung(web):
    assert web.post("/portale/accountable/fragen", json={"frage": "Ausgaben Januar?"}, headers=kopf(web, "inhaber@nord.test")).status_code == 409
