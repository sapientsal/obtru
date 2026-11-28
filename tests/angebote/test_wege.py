from fastapi.testclient import TestClient

from server.app import app
from server.angebote import abholen, ablage
from tests.angebote.listen import posten


def kopf(web, email):
    antwort = web.post("/anmelden", json={"email": email, "passwort": "ein-langes-passwort"})
    return {"Authorization": f"Bearer {antwort.json()['schluessel']}"}


def test_hochladen_ansehen_herunterladen_loeschen(personen, monkeypatch):
    web = TestClient(app)
    ich, fremd = kopf(web, "inhaber@nord.test"), kopf(web, "mitarbeiter@nord.test")
    assert web.get("/angebote", headers=ich).json() == {"listen": [], "einstellungen": ablage.EINSTELLUNGEN,
                                                       "gmail": False}
    assert web.put("/angebote?name=bild.png", content=b"x", headers=ich).status_code == 422
    nummer = web.put("/angebote?name=KW46 Corsa.xlsx", content=posten(), headers=ich).json()["id"]
    assert web.put("/angebote?name=KW46 Corsa.xlsx", content=posten(), headers=ich).status_code == 409
    liste = web.get("/angebote", headers=ich).json()["listen"][0]
    assert (liste["name"], liste["quelle"], liste["zusammenfassung"]["stueck"]) == ("KW46 Corsa.xlsx", "hochgeladen", 76)
    genau = web.get(f"/angebote/{nummer}", headers=ich).json()
    assert len(genau["fahrzeuge"]) == 2 and "daten" not in genau
    datei = web.get(f"/angebote/{nummer}/datei", headers=ich)
    assert datei.content[:2] == b"PK" and "KW46%20Corsa.xlsx" in datei.headers["content-disposition"]
    assert web.get(f"/angebote/{nummer}", headers=fremd).status_code == 404
    assert web.post("/angebote/abrufen", headers=ich).status_code == 409
    assert web.put("/angebote/einstellungen", json={"listen_von": "zwei wörter"}, headers=ich).status_code == 422
    assert web.put("/angebote/einstellungen", json={"listen_von": " Lieferant.TEST "}, headers=ich).json()["listen_von"] == "lieferant.test"

    async def hole_ab(konto, sichtbar=False):
        return {"status": "abgerufen", "neu": 1, "mails": 3}

    monkeypatch.setattr(abholen, "hole_ab", hole_ab)
    assert web.post("/angebote/abrufen", headers=ich).json() == {"status": "abgerufen", "neu": 1, "mails": 3}
    assert web.delete(f"/angebote/{nummer}", headers=fremd).status_code == 404
    assert web.delete(f"/angebote/{nummer}", headers=ich).json() == {"status": "geloescht"}


def test_haendler_einstellen_und_lesen_starten(personen):
    web = TestClient(app)
    ich = kopf(web, "inhaber@nord.test")
    assert web.get("/angebote/haendler", headers=ich).json()["haendler"] == []
    assert web.post("/angebote/haendler/lesen", headers=ich).status_code == 409                # noch nichts eingestellt
    assert web.put("/angebote/haendler/einstellungen", json={"crm_bcc": "kein mail"}, headers=ich).status_code == 422
    assert web.put("/angebote/haendler/einstellungen", json={"haendler_adresse": "http://x.de"}, headers=ich).status_code == 422
    stand = web.put("/angebote/haendler/einstellungen", json={"haendler_ansicht": " Buynow - Omar ", "crm_bcc": "7986410@BCC.hubspot.com"},
                    headers=ich).json()
    assert (stand["haendler_ansicht"], stand["crm_bcc"]) == ("Buynow - Omar", "7986410@bcc.hubspot.com")
    assert web.get("/angebote", headers=ich).json()["einstellungen"]["listen_von"] == ""     # das andere bleibt, wie es war


def test_passende_haendler_einer_liste(personen):
    web = TestClient(app)
    ich, fremd = kopf(web, "inhaber@nord.test"), kopf(web, "mitarbeiter@nord.test")
    chef = personen["nord_inhaber"]
    ablage.ersetze_haendler(chef, [{"schluessel": "h/1", "name": "Opel Zentrum", "marken": ["Opel"], "max_km": None, "max_jahre": None,
                                    "emails": ["o@z.test"], "felder": {}}])
    nummer = web.put("/angebote?name=KW46.xlsx", content=posten(), headers=ich).json()["id"]
    assert [h["grund"] for h in web.get(f"/angebote/{nummer}/haendler", headers=ich).json()] == ["Opel · 76 von 76 Stück passen"]
    assert web.post(f"/angebote/{nummer}/zuordnen", headers=ich).json() == {"passende": 1}
    assert web.get(f"/angebote/{nummer}/haendler", headers=fremd).status_code == 404
