import asyncio

from fastapi.testclient import TestClient

from server.anrufe import ablage, auswerten, wege
from server.app import app
from server.meetings import ablage as meetings
from tests.anrufe.beispiel import MITSCHRIFT


def _kopf(web, email):
    return {"Authorization": f"Bearer {web.post('/anmelden', json={'email': email, 'passwort': 'ein-langes-passwort'}).json()['schluessel']}"}


def test_liste_und_ein_anruf_nur_fuer_die_person(personen):
    chef, web = personen["nord_inhaber"], TestClient(app)
    ich, kollege = _kopf(web, "inhaber@nord.test"), _kopf(web, "mitarbeiter@nord.test")
    assert web.get("/anrufe", headers=ich).json() == {"erlaubt": True, "leitung": True, "anrufe": []}
    anruf = meetings.lege_an(chef, "anruf", MITSCHRIFT, "bereit", 95)
    meetings.lege_an(chef, "vor_ort", MITSCHRIFT, "bereit")
    liste = web.get("/anrufe", headers=ich).json()["anrufe"]
    assert [a["id"] for a in liste] == [str(anruf)] and liste[0]["auswertung"] is None
    wartet = web.get(f"/anrufe/{anruf}", headers=ich).json()
    assert wartet["stand"] == "wartet" and wartet["auswertung"] == {} and wartet["mitschrift"] == MITSCHRIFT and wartet["dauer_sekunden"] == 95
    ablage.setze(chef, anruf, "fertig", {"gesamt": 7, "kunde": "Herr Brandt", "ergebnis": "termin"}, {"redeanteil": 48})
    fertig = web.get(f"/anrufe/{anruf}", headers=ich).json()
    assert fertig["stand"] == "fertig" and fertig["auswertung"]["gesamt"] == 7 and fertig["kennzahlen"] == {"redeanteil": 48}
    assert web.get("/anrufe", headers=ich).json()["anrufe"][0]["auswertung"] == {"stand": "fertig", "gesamt": 7, "kunde": "Herr Brandt", "ergebnis": "termin"}
    assert web.get(f"/anrufe/{anruf}", headers=kollege).status_code == 404 and web.get("/anrufe", headers=kollege).json()["anrufe"] == []
    assert web.post(f"/anrufe/{anruf}/nochmal", headers=kollege).status_code == 404
    assert web.post("/anrufe/probe", headers=ich).status_code == 403                               # nur in der Test-Umgebung


async def test_nochmal_wertet_im_hintergrund_neu_aus(personen, monkeypatch):
    chef, gesehen = personen["nord_inhaber"], []

    async def werte_aus(konto, anruf):
        gesehen.append(anruf["id"])

    monkeypatch.setattr(auswerten, "werte_aus", werte_aus)
    anruf = await asyncio.to_thread(meetings.lege_an, chef, "anruf", MITSCHRIFT, "bereit")
    assert await wege.nochmal(anruf, chef) == {"stand": "laeuft"}
    await asyncio.gather(*wege._laufend)
    assert gesehen == [anruf] and (await asyncio.to_thread(ablage.hole, chef, anruf))["status"] == "laeuft"
    try:
        await wege.nochmal(anruf, chef)
        raise AssertionError("läuft schon")
    except wege.HTTPException as fehler:
        assert fehler.status_code == 409


def test_team_uebersicht_nur_fuer_die_leitung_und_ohne_wortlaut(personen):
    chef, mitarbeiter, web = personen["nord_inhaber"], personen["nord_mitarbeiter"], TestClient(app)
    ich, kollege = _kopf(web, "inhaber@nord.test"), _kopf(web, "mitarbeiter@nord.test")
    assert web.get("/anrufe/team", headers=kollege).status_code == 403 and web.get("/anrufe", headers=kollege).json()["leitung"] is False
    for note in (4, 5, 6):
        anruf = meetings.lege_an(mitarbeiter, "anruf", MITSCHRIFT, "bereit", 95)
        ablage.setze(mitarbeiter, anruf, "fertig", {"verkaeufer": "Stimme 1", "gesamt": note, "kunde": "Herr Brandt", "ergebnis": "offen", "zusammenfassung": "Geheimer Wortlaut",
                                                    "phasen": [{"phase": "nutzen", "note": 2}], "einwaende": []}, {"redeanteil": 70, "fragen": 2})
    antwort = web.get("/anrufe/team?tage=7", headers=ich)
    team = antwort.json()
    assert team["tage"] == 7 and [(p["name"], p["anrufe"], p["gesamt"]) for p in team["personen"]] == [("mitarbeiter nord", 3, 5.0)]
    assert "Nutzen zeigen: im Schnitt 2,0 von 5" in team["personen"][0]["schwaechen"] and "Brandt" not in antwort.text and "Geheim" not in antwort.text
    assert web.get("/anrufe/team?tage=12", headers=ich).json()["tage"] == 30
    from server.kern import protokoll
    assert protokoll.lies(chef)[0]["aktion"] == "team_angesehen"
