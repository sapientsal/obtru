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


def test_aufraeumen_entscheiden_und_wiederherstellen(web, personen):
    from server.gedaechtnis import aufraeumen
    chef, ich, kollege = personen["nord_inhaber"], kopf(web, "inhaber@nord.test"), kopf(web, "mitarbeiter@nord.test")
    a, b = ablage.lege_an(chef, "ich", "stil", "Du schreibst kurz.", "gesagt"), ablage.lege_an(chef, "ich", "stil", "Du magst kurze Mails.", "gesagt")
    alt = ablage.lege_an(chef, "ich", "vorhaben", "Du baust einen Webshop.", "gesagt")
    aufraeumen.schlage_vor(chef, "ich", "doppelt", [a, b], "Du schreibst Mails kurz.")
    aufraeumen.schlage_vor(chef, "ich", "veraltet", [alt], zusatz="2026-08-01")
    offen = web.get("/gedaechtnis", headers=ich).json()["aufraeumen"]
    assert [v["art"] for v in offen] == ["doppelt", "veraltet"] and offen[0]["antworten"] == ["zusammen", "lassen"]
    assert "Zusammenführen zu „Du schreibst Mails kurz.“?" in offen[0]["frage"] and [e["text"] for e in offen[0]["eintraege"]] == ["Du schreibst kurz.", "Du magst kurze Mails."]
    assert web.get("/gedaechtnis", headers=kollege).json()["aufraeumen"] == []
    assert web.post(f"/gedaechtnis/aufraeumen/{offen[0]['id']}", json={"antwort": "zusammen"}, headers=kollege).status_code == 404
    assert web.post(f"/gedaechtnis/aufraeumen/{offen[0]['id']}", json={"antwort": "stimmt"}, headers=ich).status_code == 404
    assert web.post(f"/gedaechtnis/aufraeumen/{offen[0]['id']}", json={"antwort": "zusammen"}, headers=ich).json() == {"status": "zusammengefuehrt"}
    assert web.post(f"/gedaechtnis/aufraeumen/{offen[1]['id']}", json={"antwort": "vorbei"}, headers=ich).json() == {"status": "beendet"}
    stand = web.get("/gedaechtnis", headers=ich).json()
    assert [e["text"] for e in stand["ich"]] == ["Du schreibst Mails kurz."] and stand["aufraeumen"] == []
    assert len(stand["frueher"]) == 3 and all(e["wiederherstellbar"] for e in stand["frueher"])
    assert web.post(f"/gedaechtnis/{alt}/wiederherstellen", headers=kollege).status_code == 404
    assert web.post(f"/gedaechtnis/{alt}/wiederherstellen", headers=ich).json() == {"status": "gilt"}
    assert web.post(f"/gedaechtnis/{alt}/wiederherstellen", headers=ich).status_code == 404
    assert sorted(e["text"] for e in web.get("/gedaechtnis", headers=ich).json()["ich"]) == ["Du baust einen Webshop.", "Du schreibst Mails kurz."]


def test_chronik_in_der_uebersicht_und_loeschen(web, personen):
    from datetime import date

    from server.gedaechtnis import chronik
    chef, ich, kollege = personen["nord_inhaber"], kopf(web, "inhaber@nord.test"), kopf(web, "mitarbeiter@nord.test")
    chronik._speichere(chef, date(2026, 11, 1), "Du hast den Webshop begonnen.")
    eintrag = web.get("/gedaechtnis", headers=ich).json()["chronik"][0]
    assert (eintrag["name"], eintrag["text"]) == ("November 2026", "Du hast den Webshop begonnen.") and web.get("/gedaechtnis", headers=kollege).json()["chronik"] == []
    assert web.delete(f"/gedaechtnis/chronik/{eintrag['id']}", headers=kollege).status_code == 404
    assert web.delete(f"/gedaechtnis/chronik/{eintrag['id']}", headers=ich).json() == {"status": "geloescht"}


def test_pruefsatz_nur_fuer_die_leitung(web, personen, monkeypatch):
    from server.gedaechtnis import pruefsatz, wege
    ich, kollege = kopf(web, "inhaber@nord.test"), kopf(web, "mitarbeiter@nord.test")
    assert web.get("/gedaechtnis/pruefsatz/stand", headers=kollege).status_code == 403 and web.post("/gedaechtnis/pruefsatz", headers=kollege).status_code == 403
    stand = web.get("/gedaechtnis/pruefsatz/stand", headers=ich).json()
    assert stand["faelle"] >= 12 and stand["kategorien"]["zeit"] == "Zeit" and "laeuft" in stand
    gestartet = []
    monkeypatch.setattr(pruefsatz, "starte", lambda konto: not gestartet and not gestartet.append(konto["id"]))
    assert web.post("/gedaechtnis/pruefsatz", headers=ich).status_code == 200 and web.post("/gedaechtnis/pruefsatz", headers=ich).status_code == 409
    monkeypatch.setattr(wege, "grenze_erreicht", lambda firma, art: True)
    assert web.post("/gedaechtnis/pruefsatz", headers=ich).status_code == 429 and len(gestartet) == 1
