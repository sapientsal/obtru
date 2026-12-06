import time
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
    erkundet = []
    monkeypatch.setattr(ablauf, "starte_erkunden", lambda konto, portal: erkundet.append(portal.id) or True)   # eigener Test in test_ablauf
    with TestClient(app) as client:
        client.erkundet = erkundet          # hält die Ereignisschleife offen, damit das Einloggen im Hintergrund weiterläuft
        yield client


def warte(web, ich, pfad, bis=("fertig", "fehler")):
    for _ in range(300):
        stand = web.get(pfad, headers=ich).json()
        if stand["zustand"] in bis:
            return stand
        time.sleep(0.1)
    raise AssertionError(stand)


def kopf(web, email):
    antwort = web.post("/anmelden", json={"email": email, "passwort": "ein-langes-passwort"})
    return {"Authorization": f"Bearer {antwort.json()['schluessel']}"}


def test_anmelden_fragen_abmelden(web, personen, portal, monkeypatch):
    ich, chef = kopf(web, "inhaber@nord.test"), personen["nord_inhaber"]
    stand = web.get("/portale", headers=ich).json()
    assert [(p["id"], p["verbunden"], p["freigeschaltet"]) for p in stand["portale"]] == [("accountable", False, False), ("crm", False, True), ("hubspot", False, True)]
    assert web.post("/portale/gibts/anmelden", json={"adresse": "x", "benutzer": "a", "passwort": "b"}, headers=ich).status_code == 404
    assert web.get("/portale/crm/anmeldung", headers=ich).status_code == 404
    assert web.post("/portale/crm/anmelden", json={"adresse": f"{portal.adresse}/login", "benutzer": "salem@unfold.test", "passwort": "falsch"},
                    headers=ich).status_code == 202
    falsch = warte(web, ich, "/portale/crm/anmeldung")
    assert falsch["zustand"] == "fehler" and "Falsches Passwort" in falsch["meldung"]
    assert web.get("/portale/crm/fehlbild", headers=ich).content[:2] == b"\xff\xd8"
    assert web.get("/portale/crm/fehlbild", headers=kopf(web, "mitarbeiter@nord.test")).status_code == 404
    assert web.post("/portale/crm/anmelden", json={"adresse": "x"}, headers=ich).status_code == 422
    portal.mit_pruefung = True                                                      # mit Mensch-Prüfung wie bei Accountable
    assert web.post("/portale/crm/anmelden", json={"adresse": f"{portal.adresse}/login", "benutzer": "salem@unfold.test", "passwort": "richtig"},
                    headers=ich).json() == {"status": "laeuft"}
    stand = warte(web, ich, "/portale/crm/anmeldung", bis=("braucht_dich",))
    for _ in range(50):
        if web.get("/portale/crm/anmeldung", headers=ich).json()["bild"]:
            break
        time.sleep(0.1)
    assert "Mensch" in stand["meldung"] and web.get("/portale/crm/anmeldung/bild", headers=ich).content[:2] == b"\xff\xd8"
    assert web.get("/portale/crm/anmeldung/bild", headers=kopf(web, "mitarbeiter@nord.test")).status_code == 404
    assert web.post("/portale/crm/anmeldung/text", json={"text": ""}, headers=ich).json() == {"status": "getippt"}
    assert web.post("/portale/crm/anmeldung/klick", json={"x": 110 / 1280, "y": 310 / 900}, headers=ich).json() == {"status": "geklickt"}
    time.sleep(1.2)
    assert web.post("/portale/crm/anmeldung/weiter", headers=ich).json() == {"status": "weiter"}
    assert warte(web, ich, "/portale/crm/anmeldung")["zustand"] == "fertig" and web.erkundet == ["crm"]
    assert web.post("/portale/crm/erkunden", headers=ich).json() == {"status": "laeuft"} and web.erkundet == ["crm", "crm"]
    assert web.post("/portale/accountable/erkunden", headers=ich).status_code == 409
    assert web.post("/portale/crm/anmeldung/klick", json={"x": 0, "y": 0}, headers=ich).status_code == 409
    assert web.post("/portale/crm/anmeldung/text", json={"text": "1"}, headers=ich).status_code == 409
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
    anfrage = web.get("/portale", headers=ich).json()["anfragen"][0]
    assert anfrage["frage"] == "Verträge gestern?" and anfrage["bild"] is True

    assert web.delete("/portale/crm/anmeldung", headers=ich).json() == {"status": "abgebrochen"}
    assert web.delete("/portale/crm", headers=ich).json() == {"status": "abgemeldet"}
    assert web.delete("/portale/crm", headers=ich).status_code == 404


def test_fragen_ohne_verbindung(web):
    assert web.post("/portale/accountable/fragen", json={"frage": "Ausgaben Januar?"}, headers=kopf(web, "inhaber@nord.test")).status_code == 409


def test_startseite_nur_wenn_verbunden_und_im_portal(web):
    ich = kopf(web, "inhaber@nord.test")
    assert web.put("/portale/hubspot/startseite", json={"adresse": "https://app.hubspot.com/x"}, headers=ich).status_code == 409
    assert web.put("/portale/gibtsnicht/startseite", json={"adresse": ""}, headers=ich).status_code == 404
