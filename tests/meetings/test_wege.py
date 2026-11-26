import pytest
from fastapi.testclient import TestClient

from server.app import app
from server.meetings import ablage, hintergrund, probe, stimmprobe


@pytest.fixture
def web(personen, monkeypatch):
    gestartet = []
    monkeypatch.setattr(hintergrund, "starte_sortieren", lambda konto, meeting_id: gestartet.append(meeting_id))
    klient = TestClient(app)
    klient.gestartet = gestartet
    return klient


def kopf(web, email):
    antwort = web.post("/anmelden", json={"email": email, "passwort": "ein-langes-passwort"})
    return {"Authorization": f"Bearer {antwort.json()['schluessel']}"}


def test_nacherzaehlen_ansehen_und_loeschen(web, personen):
    ich, anderer = kopf(web, "inhaber@nord.test"), kopf(web, "mitarbeiter@nord.test")
    assert web.get("/meetings").status_code == 401
    assert web.post("/meetings/nacherzaehlen", json={"text": "  "}, headers=ich).status_code == 422
    nummer = web.post("/meetings/nacherzaehlen", json={"text": "Wir haben beschlossen, zu warten."}, headers=ich).json()["id"]
    assert [str(n) for n in web.gestartet] == [nummer]
    stand = web.get("/meetings", headers=ich).json()
    assert [(m["id"], m["status"], m["punkte"]) for m in stand["meetings"]] == [(nummer, "wird_sortiert", 0)]
    assert len(stand["personen"]) == 2 and len(stand["heute"]) == 10
    meeting = web.get(f"/meetings/{nummer}", headers=ich).json()
    assert meeting["mitschrift"] == [{"wer": "inhaber nord", "text": "Wir haben beschlossen, zu warten."}]
    assert web.get(f"/meetings/{nummer}", headers=anderer).status_code == 404
    assert web.get("/meetings", headers=anderer).json()["meetings"] == []
    assert web.delete(f"/meetings/{nummer}", headers=anderer).status_code == 404
    assert web.delete(f"/meetings/{nummer}", headers=ich).status_code == 200
    assert web.get("/meetings", headers=ich).json()["meetings"] == []


def test_punkte_aendern_und_freigeben(web, personen):
    ich = kopf(web, "inhaber@nord.test")
    chef, mitarbeiter = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    nummer = ablage.lege_an(chef, "vor_ort", [{"wer": "x", "text": "y"}])
    assert web.post(f"/meetings/{nummer}/freigeben", headers=ich).status_code == 404        # noch nicht sortiert
    ablage.setze_ergebnis(chef, nummer, "Jour fixe", [
        {"art": "aufgabe", "text": "Preisliste schicken", "fuer": mitarbeiter["id"]},
        {"art": "aufgabe", "text": "Faellt weg"}, {"art": "entscheidung", "text": "Erst die Daten."}])
    punkte = web.get(f"/meetings/{nummer}", headers=ich).json()["punkte"]
    assert punkte[0]["fuer"] == {"id": str(mitarbeiter["id"]), "name": "mitarbeiter nord", "ich": False} and punkte[1]["fuer"] is None
    basis = f"/meetings/{nummer}/punkte"
    assert web.patch(f"{basis}/{punkte[0]['id']}", json={"text": "Preisliste an alle", "faellig_am": "2026-11-27"}, headers=ich).status_code == 200
    assert web.patch(f"{basis}/{punkte[0]['id']}", json={"text": " "}, headers=ich).status_code == 422
    assert web.delete(f"{basis}/{punkte[1]['id']}", headers=ich).status_code == 200
    assert web.delete(f"{basis}/{punkte[1]['id']}", headers=ich).status_code == 404
    antwort = web.post(f"/meetings/{nummer}/freigeben", headers=ich).json()
    assert antwort["uebernommen"] == {"aufgaben": 1, "zusagen": 0, "entscheidungen": 1, "vorschlaege": 0, "uebersprungen": 0}
    aufgabe = web.get("/aufgaben", headers=ich).json()["aufgaben"][0]
    assert (aufgabe["titel"], aufgabe["faellig_am"], aufgabe["herkunft"]) == ("Preisliste an alle", "2026-11-27", "meeting")
    assert web.get("/gedaechtnis", headers=ich).json()["firma"][0]["text"] == "Erst die Daten."
    assert web.post(f"/meetings/{nummer}/freigeben", headers=ich).status_code == 404
    assert web.patch(f"{basis}/{punkte[0]['id']}", json={"text": "Zu spät"}, headers=ich).status_code == 404
    assert "meeting_freigegeben" in [e["aktion"] for e in web.get("/protokoll", headers=ich).json()]


def test_nochmal_nach_fehler_und_probe(web, personen, monkeypatch):
    ich, chef = kopf(web, "inhaber@nord.test"), personen["nord_inhaber"]
    nummer = ablage.lege_an(chef, "vor_ort", [{"wer": "x", "text": "y"}])
    ablage.setze_status(chef, nummer, "bereit")
    assert web.post(f"/meetings/{nummer}/nochmal", headers=ich).status_code == 404        # fertig sortiert: nichts zu wiederholen
    ablage.setze_status(chef, nummer, "fehler")
    assert web.post(f"/meetings/{nummer}/nochmal", headers=ich).json() == {"status": "wird_sortiert"}
    assert web.gestartet == [nummer]

    async def pruefe_alle():
        return {"bestanden": 9, "anzahl": 9, "faelle": []}

    monkeypatch.setattr(probe, "pruefe_alle", pruefe_alle)
    monkeypatch.delenv("DEMO_ANMELDUNG", raising=False)
    assert web.post("/meetings/probe", headers=ich).status_code == 403
    monkeypatch.setenv("DEMO_ANMELDUNG", "1")
    assert web.post("/meetings/probe", headers=ich).json()["bestanden"] == 9


def test_stimmprobe_nur_in_der_test_umgebung(web, monkeypatch):
    async def pruefe(tempo=1.0):
        return {"anteil_richtig": 0.97}

    monkeypatch.setattr(stimmprobe, "pruefe", pruefe)
    ich = kopf(web, "inhaber@nord.test")
    monkeypatch.delenv("DEMO_ANMELDUNG", raising=False)
    assert web.post("/meetings/stimmprobe", headers=ich).status_code == 403
    monkeypatch.setenv("DEMO_ANMELDUNG", "1")
    assert web.post("/meetings/stimmprobe", headers=ich).json() == {"anteil_richtig": 0.97}


def test_stimme_benennen_und_abgerissenes_meeting_abschliessen(web, personen):
    ich, chef = kopf(web, "inhaber@nord.test"), personen["nord_inhaber"]
    nummer = ablage.lege_an(chef, "vor_ort", [{"wer": "Stimme 1", "text": "Ich schicke die Liste."}], "laeuft")
    assert web.post(f"/meetings/{nummer}/stimme", json={"stimme": "Stimme 1", "name": "Tim"}, headers=ich).status_code == 200
    assert web.post(f"/meetings/{nummer}/stimme", json={"stimme": "Stimme 1", "name": "Tom"}, headers=ich).status_code == 422
    assert web.get(f"/meetings/{nummer}", headers=ich).json()["mitschrift"][0]["wer"] == "Tim"
    assert web.post(f"/meetings/{nummer}/abschliessen", headers=ich).json() == {"status": "wird_sortiert"}
    assert web.gestartet == [nummer]
    assert web.post(f"/meetings/{nummer}/abschliessen", headers=ich).status_code == 404


def test_unterbrochenes_sortieren_laesst_sich_neu_starten(web, personen):
    ich, chef = kopf(web, "inhaber@nord.test"), personen["nord_inhaber"]
    nummer = ablage.lege_an(chef, "nacherzaehlt", [{"wer": "x", "text": "y"}])            # wird_sortiert, aber niemand arbeitet
    stand = web.get("/meetings", headers=ich).json()["meetings"][0]
    assert (stand["status"], stand["schritt"]) == ("wird_sortiert", None)
    hintergrund.setze_schritt(nummer, "stimmen")
    assert web.get(f"/meetings/{nummer}", headers=ich).json()["schritt"] == "stimmen"
    assert web.post(f"/meetings/{nummer}/nochmal", headers=ich).status_code == 404        # es wird ja gerade gearbeitet
    hintergrund.setze_schritt(nummer, None)
    assert web.post(f"/meetings/{nummer}/nochmal", headers=ich).json() == {"status": "wird_sortiert"}
    assert web.gestartet == [nummer]
