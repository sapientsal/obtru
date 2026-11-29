import pytest
from fastapi.testclient import TestClient

from server.app import app
from server.aufgaben import ablage, probe


@pytest.fixture
def web(personen):
    return TestClient(app)


def kopf(web, email):
    antwort = web.post("/anmelden", json={"email": email, "passwort": "ein-langes-passwort"})
    return {"Authorization": f"Bearer {antwort.json()['schluessel']}"}


def test_anlegen_und_uebersicht(web, personen):
    ich, chef = kopf(web, "mitarbeiter@nord.test"), kopf(web, "inhaber@nord.test")
    assert web.get("/aufgaben").status_code == 401
    antwort = web.post("/aufgaben", json={"titel": "Steuerberater anrufen", "faellig_am": "2026-11-27"}, headers=ich)
    assert antwort.status_code == 201
    stand = web.get("/aufgaben", headers=ich).json()
    aufgabe = stand["aufgaben"][0]
    assert (aufgabe["titel"], aufgabe["faellig_am"], aufgabe["status"], aufgabe["von"]) == (
        "Steuerberater anrufen", "2026-11-27", "offen", None)
    assert aufgabe["fuer"]["ich"] and aufgabe["aenderbar"] and aufgabe["abhakbar"]
    assert len(stand["personen"]) == 1 and len(stand["heute"]) == 10
    sicht = web.get("/aufgaben", headers=chef).json()
    assert sicht["aufgaben"][0]["von"] == "mitarbeiter nord" and not sicht["aufgaben"][0]["fuer"]["ich"]
    assert len(sicht["personen"]) == 2
    assert web.get("/aufgaben", headers=kopf(web, "inhaber@sued.test")).json()["aufgaben"] == []
    assert web.post("/aufgaben", json={"titel": " "}, headers=ich).status_code == 422
    fremd = str(personen["nord_inhaber"]["id"])
    assert web.post("/aufgaben", json={"titel": "Fuer den Chef", "fuer": fremd}, headers=ich).status_code == 422


def test_abhaken_aendern_loeschen(web, personen):
    ich, chef = kopf(web, "mitarbeiter@nord.test"), kopf(web, "inhaber@nord.test")
    nummer = web.post("/aufgaben", json={"titel": "Preisliste", "fuer": str(personen["nord_mitarbeiter"]["id"]),
                                         "faellig_am": "2026-11-27"}, headers=chef).json()["id"]
    assert web.patch(f"/aufgaben/{nummer}", json={"titel": "Gekapert"}, headers=ich).status_code == 404
    assert web.patch(f"/aufgaben/{nummer}", json={"titel": None}, headers=chef).status_code == 422
    assert web.patch(f"/aufgaben/{nummer}", json={"erledigt": True}, headers=ich).status_code == 200
    aufgabe = web.get("/aufgaben", headers=ich).json()["aufgaben"][0]
    assert aufgabe["status"] == "erledigt" and aufgabe["faellig_am"] == "2026-11-27" and not aufgabe["aenderbar"]
    assert web.patch(f"/aufgaben/{nummer}", json={"erledigt": False, "faellig_am": None, "titel": "Preisliste neu"},
                     headers=chef).status_code == 200
    aufgabe = web.get("/aufgaben", headers=ich).json()["aufgaben"][0]
    assert (aufgabe["status"], aufgabe["faellig_am"], aufgabe["titel"]) == ("offen", None, "Preisliste neu")
    assert web.delete(f"/aufgaben/{nummer}", headers=ich).status_code == 404
    assert web.delete(f"/aufgaben/{nummer}", headers=chef).status_code == 200
    aktionen = {e["aktion"] for e in web.get("/protokoll", headers=chef).json() if e["modul"] == "aufgaben"}
    assert aktionen == {"angelegt", "erledigt", "geaendert", "wieder_offen", "geloescht"}


def test_vorschlag_entscheiden(web, personen):
    chef, anderer = kopf(web, "inhaber@nord.test"), kopf(web, "mitarbeiter@nord.test")
    nummer = ablage.lege_an(personen["nord_inhaber"], "Patenmodell", herkunft="nebenbei", vorschlag=True)
    assert web.post(f"/aufgaben/{nummer}/entscheiden", json={"ja": True}, headers=anderer).status_code == 404
    aufgabe = web.get("/aufgaben", headers=chef).json()["aufgaben"][0]
    assert aufgabe["status"] == "vorschlag" and not aufgabe["abhakbar"]
    assert web.post(f"/aufgaben/{nummer}/entscheiden", json={"ja": True}, headers=chef).json() == {"status": "offen"}
    assert web.get("/aufgaben", headers=chef).json()["aufgaben"][0]["status"] == "offen"
    weg = ablage.lege_an(personen["nord_inhaber"], "Doch nicht", herkunft="nebenbei", vorschlag=True)
    assert web.post(f"/aufgaben/{weg}/entscheiden", json={"ja": False}, headers=chef).json() == {"status": "verworfen"}
    assert len(web.get("/aufgaben", headers=chef).json()["aufgaben"]) == 1
    from server.gedaechtnis import korrekturen
    assert [(k["bereich"], k["was"], k["worum"]) for k in korrekturen.offene(personen["nord_inhaber"])] == [
        ("aufgabe", "abgelehnt", "Vorgeschlagene Aufgabe „Doch nicht“ abgelehnt")]             # aus dem Nein lernt Obtru


def test_probe_nur_in_der_test_umgebung(web, monkeypatch):
    async def pruefe_alle():
        return {"bestanden": 14, "anzahl": 14, "faelle": []}

    monkeypatch.setattr(probe, "pruefe_alle", pruefe_alle)
    ich = kopf(web, "inhaber@nord.test")
    monkeypatch.delenv("DEMO_ANMELDUNG", raising=False)
    assert web.post("/aufgaben/probe", headers=ich).status_code == 403
    monkeypatch.setenv("DEMO_ANMELDUNG", "1")
    assert web.post("/aufgaben/probe", headers=ich).json()["bestanden"] == 14
    assert web.get("/aufgaben", headers=ich).json()["sortiert"] is False
