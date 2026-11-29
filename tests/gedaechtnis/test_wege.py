import pytest
from fastapi.testclient import TestClient

from server.app import app
from server.gedaechtnis import ablage, probe


@pytest.fixture
def web(personen):
    return TestClient(app)


def kopf(web, email):
    antwort = web.post("/anmelden", json={"email": email, "passwort": "ein-langes-passwort"})
    return {"Authorization": f"Bearer {antwort.json()['schluessel']}"}


def test_uebersicht_zeigt_eigenes_firma_und_kennenlernen(web, personen):
    ablage.lege_an(personen["nord_inhaber"], "ich", "stil", "Du schreibst per Du.", "kennenlernen")
    stand = web.get("/gedaechtnis", headers=kopf(web, "inhaber@nord.test")).json()
    assert [e["text"] for e in stand["ich"]] == ["Du schreibst per Du."]
    assert stand["ich"][0]["aenderbar"] and stand["ich"][0]["herkunft"] == "kennenlernen"
    assert stand["kennenlernen"]["erledigt"] == 1 and stand["darf_entscheiden"] is True
    assert stand["arten"]["ich"]["stil"] == "So schreibst und sprichst du" and stand["lernt"] is False
    fremd = web.get("/gedaechtnis", headers=kopf(web, "inhaber@sued.test")).json()
    assert fremd["ich"] == [] and fremd["firma"] == []
    assert web.get("/gedaechtnis").status_code == 401


def test_aendern_und_loeschen(web, personen):
    nummer = ablage.lege_an(personen["nord_inhaber"], "ich", "ziele", "Altes Ziel.", "gesagt")
    ich, anderer = kopf(web, "inhaber@nord.test"), kopf(web, "mitarbeiter@nord.test")
    assert web.patch(f"/gedaechtnis/{nummer}", json={"text": "Gekapert"}, headers=anderer).status_code == 404
    assert web.patch(f"/gedaechtnis/{nummer}", json={"text": ""}, headers=ich).status_code == 422
    assert web.patch(f"/gedaechtnis/{nummer}", json={"text": "Neues Ziel."}, headers=ich).status_code == 200
    stand = web.get("/gedaechtnis", headers=ich).json()
    assert stand["ich"][0]["text"] == "Neues Ziel." and [(e["text"], e["abgeloest"]) for e in stand["frueher"]] == [("Altes Ziel.", True)]
    aktuell = stand["ich"][0]["id"]
    assert web.delete(f"/gedaechtnis/{aktuell}", headers=anderer).status_code == 404
    assert web.delete(f"/gedaechtnis/{aktuell}", headers=ich).status_code == 200
    stand = web.get("/gedaechtnis", headers=ich).json()
    assert stand["ich"] == [] and stand["frueher"] == []                       # vergessen samt früherer Fassung
    aktionen = [e["aktion"] for e in web.get("/protokoll", headers=ich).json()]
    assert "geaendert" in aktionen and "geloescht" in aktionen


def test_vorschlag_fuer_die_firma_entscheidet_nur_die_leitung(web, personen):
    nummer = ablage.lege_an(personen["nord_mitarbeiter"], "firma", "regel", "Neue Partner bekommen einen Paten.", "nebenbei")
    mitarbeiter, chef = kopf(web, "mitarbeiter@nord.test"), kopf(web, "inhaber@nord.test")
    eigener = web.get("/gedaechtnis", headers=mitarbeiter).json()
    assert len(eigener["vorschlaege"]) == 1 and eigener["darf_entscheiden"] is False
    assert web.post(f"/gedaechtnis/{nummer}/entscheiden", json={"ja": True}, headers=mitarbeiter).status_code == 404
    sicht = web.get("/gedaechtnis", headers=chef).json()["vorschlaege"][0]
    assert sicht["von"] == "mitarbeiter nord" and sicht["status"] == "vorschlag"
    assert web.post(f"/gedaechtnis/{nummer}/entscheiden", json={"ja": True}, headers=chef).json() == {"status": "gilt"}
    stand = web.get("/gedaechtnis", headers=mitarbeiter).json()
    assert [e["text"] for e in stand["firma"]] == ["Neue Partner bekommen einen Paten."] and stand["vorschlaege"] == []
    assert stand["firma"][0]["aenderbar"] is False


def test_probe_nur_in_der_test_umgebung(web, monkeypatch):
    async def pruefe_alle():
        return {"bestanden": 12, "anzahl": 12, "faelle": []}

    monkeypatch.setattr(probe, "pruefe_alle", pruefe_alle)
    ich = kopf(web, "inhaber@nord.test")
    monkeypatch.delenv("DEMO_ANMELDUNG", raising=False)
    assert web.post("/gedaechtnis/probe", headers=ich).status_code == 403
    monkeypatch.setenv("DEMO_ANMELDUNG", "1")
    assert web.post("/gedaechtnis/probe", headers=ich).json()["bestanden"] == 12


def test_beenden(web, personen):
    nummer = ablage.lege_an(personen["nord_inhaber"], "ich", "vorhaben", "Du führst das CRM ein.", "gesagt")
    ich = kopf(web, "inhaber@nord.test")
    assert web.post(f"/gedaechtnis/{nummer}/beenden", headers=kopf(web, "mitarbeiter@nord.test")).status_code == 404
    assert web.post(f"/gedaechtnis/{nummer}/beenden", headers=ich).json() == {"status": "beendet"}
    stand = web.get("/gedaechtnis", headers=ich).json()
    assert stand["ich"] == [] and stand["frueher"][0]["abgeloest"] is False and stand["frueher"][0]["galt_bis"]
    assert web.post(f"/gedaechtnis/{nummer}/beenden", headers=ich).status_code == 404
