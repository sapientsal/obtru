from fastapi.testclient import TestClient

from server.app import app
from server.leads import ablage, auftrag, funde, gespraech, lauf
from tests.leads.test_funde import fund
from tests.leads.test_gespraech import stelle, vorschlag


def kopf(web, email):
    return {"Authorization": f"Bearer {web.post('/anmelden', json={'email': email, 'passwort': 'ein-langes-passwort'}).json()['schluessel']}"}


def test_suchplan_aus_der_app_bis_zum_ja(personen, monkeypatch):
    web = TestClient(app)
    ich, kollege, fremd = kopf(web, "inhaber@nord.test"), kopf(web, "mitarbeiter@nord.test"), kopf(web, "inhaber@sued.test")
    stelle(monkeypatch, vorschlag())
    assert web.post("/leads/auftraege", json={"text": "x"}, headers=ich).status_code == 422
    antwort = web.post("/leads/auftraege", json={"text": "Welche Netzbetreiber suchen Vertriebspartner?"}, headers=ich).json()
    nummer = antwort["auftrag"]["id"]
    assert antwort["meldung"] == "" and antwort["auftrag"]["auftrag"]["land"] == "Deutschland"
    stand = web.get("/leads", headers=ich).json()
    assert [a["id"] for a in stand["auftraege"]] == [nummer] and stand["stufen"]["gruendlich"]["kosten"] == "geschätzt 2 bis 5 Euro"
    assert stand["profil"]["angebot"] == "Glasfaser im Haustürvertrieb" and stand["quellenarten"]["presse"]["ampel"] == "gruen"
    for anderer in (kollege, fremd):
        assert web.get("/leads", headers=anderer).json()["auftraege"] == []
        assert web.post(f"/leads/auftraege/{nummer}/bestaetigen", json={"stufe": "schnell"}, headers=anderer).status_code == 404
        assert web.post(f"/leads/auftraege/{nummer}/verwerfen", headers=anderer).status_code == 404
    assert web.post(f"/leads/auftraege/{nummer}/bestaetigen", json={"stufe": "teuer"}, headers=ich).status_code == 422
    gestartet = []
    monkeypatch.setattr(lauf, "starte", lambda konto, eintrag: gestartet.append((eintrag["id"], eintrag["stufe"])))
    fertig = web.post(f"/leads/auftraege/{nummer}/bestaetigen", json={"stufe": "schnell"}, headers=ich).json()
    assert (fertig["status"], fertig["stufe"]) == ("laeuft", "schnell") and len(gestartet) == 1
    assert web.post(f"/leads/auftraege/{nummer}/bestaetigen", json={"stufe": "schnell"}, headers=ich).status_code == 404
    assert web.post(f"/leads/auftraege/{nummer}/starten", headers=kollege).status_code == 404
    assert web.post(f"/leads/auftraege/{nummer}/starten", headers=ich).json()["status"] == "laeuft" and len(gestartet) == 2
    ablage.setze_status(personen["nord_inhaber"], nummer, "laeuft")
    assert web.post(f"/leads/auftraege/{nummer}/starten", headers=ich).status_code == 409
    ablage.setze_status(personen["nord_inhaber"], nummer, "fertig", "1 Firma gefunden.")
    funde.speichere(personen["nord_inhaber"], nummer, fund())
    gefunden = web.get("/leads", headers=ich).json()["funde"]
    assert [f["name"] for f in gefunden] == ["Stadtwerke Beispiel GmbH"] and web.get("/leads", headers=kollege).json()["funde"] == []
    assert web.post(f"/leads/funde/{gefunden[0]['id']}/verwerfen", headers=kollege).status_code == 404
    funde.speichere(personen["nord_inhaber"], nummer, fund(name="Zweite GmbH", website="zweite.de"))
    assert web.post(f"/leads/funde/{gefunden[0]['id']}/verwerfen", headers=ich).json() == {"status": "verworfen"}
    assert [f["name"] for f in web.get("/leads", headers=ich).json()["funde"]] == ["Zweite GmbH"]
    assert web.post(f"/leads/auftraege/{nummer}/verwerfen", headers=ich).json() == {"status": "verworfen"}
    leer = web.get("/leads", headers=ich).json()
    assert leer["auftraege"] == [] and leer["funde"] == []          # mit dem Auftrag gehen seine Funde


def test_rueckfrage_und_profil(personen, monkeypatch):
    web = TestClient(app)
    ich, kollege = kopf(web, "inhaber@nord.test"), kopf(web, "mitarbeiter@nord.test")
    stelle(monkeypatch, auftrag.Entwurf(rueckfrage="Was bietet deine Firma an?"))
    antwort = web.post("/leads/auftraege", json={"text": "Such mir neue Kunden"}, headers=ich).json()
    assert antwort["auftrag"] is None and "Was bietet deine Firma an?" in antwort["meldung"]
    assert antwort["meldung"] == "Für den Suchplan fehlt noch etwas. Was bietet deine Firma an?"
    monkeypatch.setattr(gespraech, "grenze_erreicht", lambda firma, art: True)
    leer = web.post("/leads/auftraege", json={"text": "Such mir neue Kunden"}, headers=ich).json()
    assert leer["meldung"].endswith("gerade nicht vorbereiten.") and "Sag das" not in leer["meldung"]
    monkeypatch.undo()
    assert web.put("/leads/profil", json={"angebot": "Glasfaser"}, headers=kollege).status_code == 403
    assert web.put("/leads/profil", json={"angebot": "Glasfaser", "gebiet": "Niedersachsen"}, headers=ich).json()["gebiet"] == "Niedersachsen"
    assert web.get("/leads", headers=kollege).json()["profil"]["angebot"] == "Glasfaser"


def test_kontakte_suchen_lassen(personen, monkeypatch):
    web, chef = TestClient(app), personen["nord_inhaber"]
    ich, kollege = kopf(web, "inhaber@nord.test"), kopf(web, "mitarbeiter@nord.test")
    nummer = ablage.lege_an(chef, "x", {"ziel": "Partner finden"}, {"sucher": []}, [])["id"]
    funde.speichere(chef, nummer, fund())
    funde.speichere(chef, nummer, fund(art="ort", name="Rosdorf", website=""))
    firma, ort = funde.liste(chef)
    gestartet = []
    monkeypatch.setattr(lauf, "starte_kontakte", lambda konto, gesucht, auftraege: gestartet.append(([f["name"] for f in gesucht], auftraege[nummer])))
    assert web.post(f"/leads/funde/{firma['id']}/kontakt", headers=kollege).status_code == 404
    assert web.post(f"/leads/funde/{ort['id']}/kontakt", headers=ich).status_code == 404
    assert web.post(f"/leads/funde/{firma['id']}/kontakt", headers=ich).json() == {"status": "laeuft", "firmen": 1}
    assert web.post(f"/leads/auftraege/{nummer}/kontakte", headers=ich).json()["firmen"] == 1
    assert gestartet == [(["Stadtwerke Beispiel GmbH"], {"ziel": "Partner finden"})] * 2
    funde.setze_kontakt_stand(chef, [firma["id"]], "laeuft")
    assert web.post(f"/leads/auftraege/{nummer}/kontakte", headers=ich).status_code == 409
    stand = web.get("/leads", headers=ich).json()
    assert stand["kontakt_kosten"].startswith("geschätzt") and stand["funde"][0]["kontakt_stand"] == "laeuft" and stand["funde"][0]["kontakte"] == []


def test_anrufliste_ergebnis_und_sperrliste(personen):
    web, chef = TestClient(app), personen["nord_inhaber"]
    ich, kollege, fremd = kopf(web, "inhaber@nord.test"), kopf(web, "mitarbeiter@nord.test"), kopf(web, "inhaber@sued.test")
    nummer = ablage.lege_an(chef, "x", {"ziel": "Partner finden"}, {"sucher": []}, [])["id"]
    funde.speichere(chef, nummer, fund())
    firma = funde.liste(chef)[0]["id"]
    assert web.post(f"/leads/funde/{firma}/liste", json={}, headers=kollege).status_code == 404
    assert web.post(f"/leads/funde/{firma}/liste", json={}, headers=ich).json() == {"status": "auf_liste"}
    stand = web.get("/leads", headers=ich).json()
    assert [e["name"] for e in stand["anrufliste"]["heute"]] == ["Stadtwerke Beispiel GmbH"] and stand["ergebnisse"]["mailbox"] == "Mailbox"
    assert web.post(f"/leads/funde/{firma}/anruf", json={"ergebnis": "gewonnen"}, headers=ich).status_code == 422
    assert web.post(f"/leads/funde/{firma}/anruf", json={"ergebnis": "mailbox"}, headers=kollege).status_code == 404
    antwort = web.post(f"/leads/funde/{firma}/anruf", json={"ergebnis": "rueckruf", "notiz": "Freitag", "wiedervorlage": "2099-01-02"}, headers=ich).json()
    assert antwort["wiedervorlage"] == "2099-01-02" and web.get("/leads", headers=ich).json()["anrufliste"]["spaeter"][0]["versuche"] == 1
    assert web.post(f"/leads/funde/{firma}/anruf", json={"ergebnis": "nicht_mehr_anrufen"}, headers=ich).json()["anruf_stand"] == "gesperrt"
    gesperrt = web.get("/leads", headers=kollege).json()["gesperrt"]
    assert [s["name"] for s in gesperrt] == ["Stadtwerke Beispiel GmbH"] and web.get("/leads", headers=fremd).json()["gesperrt"] == []
    assert web.post(f"/leads/funde/{firma}/liste", json={"an": True}, headers=ich).status_code == 409
    assert web.delete(f"/leads/sperren/{gesperrt[0]['id']}", headers=kollege).status_code == 403
    assert web.delete(f"/leads/sperren/{gesperrt[0]['id']}", headers=fremd).status_code == 404
    assert web.delete(f"/leads/sperren/{gesperrt[0]['id']}", headers=ich).json() == {"status": "entsperrt"}


def test_telefonanlage_ueber_die_adressen(personen, monkeypatch):
    from server.kern import tresor
    from server.leads import telefon

    monkeypatch.setenv("OBTRU_TRESOR_SCHLUESSEL", tresor.neuer_schluessel())
    web, chef, gewaehlt = TestClient(app), personen["nord_inhaber"], []

    async def rufe_an(schluessel_id, geheimnis, agent_id, nummer):
        gewaehlt.append(nummer)

    monkeypatch.setattr(telefon.anbieter.cloudtalk, "rufe_an", rufe_an)
    ich = kopf(web, "inhaber@nord.test")
    nummer = ablage.lege_an(chef, "x", {"ziel": "Partner finden"}, {"sucher": []}, [])["id"]
    funde.speichere(chef, nummer, fund())
    firma = funde.liste(chef)[0]["id"]
    funde.speichere_kontakt(chef, firma, {"zentrale": "0551 3010", "zentrale_geprueft": True, "gespraechseinstieg": "", "personen": []})
    assert web.post(f"/leads/funde/{firma}/anrufen", json={}, headers=ich).status_code == 409
    assert web.put("/leads/telefonanlage", json={"schluessel_id": "kennung", "geheimnis": "geheim", "agent_id": "x1"}, headers=ich).status_code == 422
    assert web.put("/leads/telefonanlage", json={"schluessel_id": "kennung", "geheimnis": "geheim", "agent_id": "4711"}, headers=ich).json()["verbunden"]
    stand = web.get("/leads", headers=ich).json()
    assert stand["telefonanlage"] == {"verbunden": True, "name": "CloudTalk", "agent": "Agent 4711"} and "geheim" not in str(stand)
    assert web.post(f"/leads/funde/{firma}/anrufen", json={}, headers=ich).json()["status"] == "klingelt" and gewaehlt == ["0551 3010"]
    assert web.delete("/leads/telefonanlage", headers=ich).json() == {"status": "getrennt"} and web.delete("/leads/telefonanlage", headers=ich).status_code == 404


def test_handynummern_sind_aus_bis_freigeschaltet(personen, monkeypatch):
    from server.leads import handy

    web, chef = TestClient(app), personen["nord_inhaber"]
    ich = kopf(web, "inhaber@nord.test")
    nummer = ablage.lege_an(chef, "x", {"ziel": "Partner finden"}, {"sucher": []}, [])["id"]
    funde.speichere(chef, nummer, fund())
    firma = funde.liste(chef)[0]["id"]
    funde.speichere_kontakt(chef, firma, {"zentrale": "", "zentrale_geprueft": False, "gespraechseinstieg": "", "personen": [
        {"name": "Maria Muster", "rolle": "", "abteilung": "", "telefon": "", "telefon_geprueft": False, "email": "", "email_stufe": "", "name_geprueft": True,
         "quelle_url": "", "zitat": ""}]})
    mensch = funde.liste(chef)[0]["kontakte"][0]["id"]
    assert web.get("/leads", headers=ich).json()["handynummern"] == {"an": False, "kosten": handy.KOSTEN_TEXT, "anbieter": "FullEnrich", "gefragt": 0, "gefunden": 0}
    assert web.post(f"/leads/kontakte/{mensch}/handynummer", headers=ich).status_code == 403
    monkeypatch.setenv("OBTRU_HANDYNUMMERN", "ja")
    monkeypatch.setenv("FULLENRICH_API_KEY", "geheim")
    gestartet = []
    monkeypatch.setattr(handy, "starte", lambda konto, kontakt_id: gestartet.append(kontakt_id))
    assert web.post(f"/leads/kontakte/{mensch}/handynummer", headers=ich).json() == {"status": "laeuft"} and len(gestartet) == 1
    assert web.post(f"/leads/kontakte/{mensch}/handynummer", headers=kopf(web, "mitarbeiter@nord.test")).status_code == 409
