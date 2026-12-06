from fastapi.testclient import TestClient

from server.app import app
from server.termine import ablage, gespraech
from tests.termine.conftest import wunsch


def kopf(web, email):
    return {"Authorization": f"Bearer {web.post('/anmelden', json={'email': email, 'passwort': 'ein-langes-passwort'}).json()['schluessel']}"}


def test_aendern_ja_und_nein(personen, outlook):
    chef, web = personen["nord_inhaber"], TestClient(app)
    ich, fremd = kopf(web, "inhaber@nord.test"), kopf(web, "mitarbeiter@nord.test")
    v = ablage.lege_an(chef, wunsch(), "outlook", [])
    gespraech.beantrage(chef, v)
    stand = web.get("/termine", headers=ich).json()
    assert stand["kalender"] == "outlook" and stand["vorschlaege"][0]["wann"] == "Freitag, 4.12., 10:00 bis 11:00 Uhr"
    assert web.post(f"/termine/{v['id']}/ja", headers=fremd).status_code == 404
    assert web.put(f"/termine/{v['id']}", json={"beginn": "2026-12-04T15:00:00", "ende": "2026-12-04T14:00:00"}, headers=ich).status_code == 422
    neu = web.put(f"/termine/{v['id']}", json={"beginn": "2026-12-04T14:00:00", "ende": "2026-12-04T15:00:00"}, headers=ich).json()
    assert neu["wann"] == "Freitag, 4.12., 14:00 bis 15:00 Uhr" and neu["freigabe_id"] != str(v["freigabe_id"] or "")
    assert web.post(f"/termine/{v['id']}/ja", headers=ich).json() == {"status": "eingetragen"}
    assert outlook["gerufen"][0][1]["beginn"] == "2026-12-04T14:00:00"
    assert web.post(f"/termine/{v['id']}/ja", headers=ich).status_code == 409
    zweiter = ablage.lege_an(chef, wunsch(), "outlook", [])
    gespraech.beantrage(chef, zweiter)
    assert web.post(f"/termine/{zweiter['id']}/nein", headers=ich).json() == {"status": "verworfen"}
    assert len(outlook["gerufen"]) == 1


def test_fehler_und_neuer_versuch(personen, outlook):
    chef, web = personen["nord_inhaber"], TestClient(app)
    ich = kopf(web, "inhaber@nord.test")
    v = ablage.lege_an(chef, wunsch(), "outlook", [])
    gespraech.beantrage(chef, v)
    outlook["kaputt"] = True
    antwort = web.post(f"/termine/{v['id']}/ja", headers=ich)
    assert antwort.status_code == 502 and "503" in antwort.json()["detail"]
    outlook["kaputt"] = False
    assert web.post(f"/termine/{v['id']}/ja", headers=ich).json() == {"status": "eingetragen"}


def test_als_datei_ohne_kalender(personen):
    chef, web = personen["nord_inhaber"], TestClient(app)
    ich = kopf(web, "inhaber@nord.test")
    v = ablage.lege_an(chef, wunsch(), "datei", [])
    assert web.post(f"/termine/{v['id']}/ja", headers=ich).status_code == 409
    antwort = web.get(f"/termine/{v['id']}/datei", headers=ich)
    assert antwort.status_code == 200 and antwort.headers["content-type"].startswith("text/calendar")
    assert "SUMMARY:Preisliste mit Tim" in antwort.text and ablage.hole(chef, v["id"])["status"] == "eingetragen"


def test_zeit_aendern_und_ablehnen_werden_korrekturen(personen, outlook, monkeypatch):
    from server.gedaechtnis import tuer as gedaechtnis

    gemerkt = []
    monkeypatch.setattr(gedaechtnis, "merke_korrektur", lambda *a: gemerkt.append(a[1:]))
    chef, web = personen["nord_inhaber"], TestClient(app)
    ich = kopf(web, "inhaber@nord.test")
    v = ablage.lege_an(chef, wunsch(), "outlook", [])
    web.put(f"/termine/{v['id']}", json={"beginn": "2026-12-04T14:00:00", "ende": "2026-12-04T15:00:00"}, headers=ich)
    web.post(f"/termine/{v['id']}/nein", headers=ich)
    assert gemerkt[0][:4] == ("termin", "geaendert", "Freitag, 4.12., 10:00 bis 11:00 Uhr", "Freitag, 4.12., 14:00 bis 15:00 Uhr")
    assert gemerkt[1][:2] == ("termin", "abgelehnt") and "Preisliste mit Tim" in gemerkt[1][4]
