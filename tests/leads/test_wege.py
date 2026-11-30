from fastapi.testclient import TestClient

from server.app import app
from server.leads import auftrag, gespraech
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
    assert [a["id"] for a in stand["auftraege"]] == [nummer] and stand["stufen"]["gruendlich"]["kosten"] == "geschätzt 1 bis 3 Euro"
    assert stand["profil"]["angebot"] == "Glasfaser im Haustürvertrieb" and stand["quellenarten"]["presse"]["ampel"] == "gruen"
    for anderer in (kollege, fremd):
        assert web.get("/leads", headers=anderer).json()["auftraege"] == []
        assert web.post(f"/leads/auftraege/{nummer}/bestaetigen", json={"stufe": "schnell"}, headers=anderer).status_code == 404
        assert web.post(f"/leads/auftraege/{nummer}/verwerfen", headers=anderer).status_code == 404
    assert web.post(f"/leads/auftraege/{nummer}/bestaetigen", json={"stufe": "teuer"}, headers=ich).status_code == 422
    fertig = web.post(f"/leads/auftraege/{nummer}/bestaetigen", json={"stufe": "schnell"}, headers=ich).json()
    assert (fertig["status"], fertig["stufe"]) == ("bestaetigt", "schnell")
    assert web.post(f"/leads/auftraege/{nummer}/bestaetigen", json={"stufe": "schnell"}, headers=ich).status_code == 404
    assert web.post(f"/leads/auftraege/{nummer}/verwerfen", headers=ich).json() == {"status": "verworfen"}
    assert web.get("/leads", headers=ich).json()["auftraege"] == []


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
