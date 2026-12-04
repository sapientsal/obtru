from fastapi.testclient import TestClient

from server.anbindungen import tuer as anbindungen
from server.app import app
from server.angebote import abholen, ablage, entwerfen
from tests.angebote.listen import posten


def kopf(web, email):
    return {"Authorization": f"Bearer {web.post('/anmelden', json={'email': email, 'passwort': 'ein-langes-passwort'}).json()['schluessel']}"}


def test_mails_ansehen_aendern_freigeben(personen, monkeypatch):
    monkeypatch.setattr(entwerfen, "erstelle_still", lambda konto: _nichts())
    chef = personen["nord_inhaber"]
    ablage.ersetze_haendler(chef, [{"schluessel": "h/1", "name": "Opel Zentrum", "marken": ["Opel"], "max_km": None, "max_jahre": None,
                                    "emails": ["o@zentrum.test"], "felder": {}}])
    abholen.nimm_auf(chef, "KW46.xlsx", posten(), "hochgeladen")
    with TestClient(app) as web:
        ich, fremd = kopf(web, "inhaber@nord.test"), kopf(web, "mitarbeiter@nord.test")
        assert web.get("/angebote/mails", headers=ich).json()["mails"] == []
        assert web.post("/angebote/mails/schreiben", headers=ich).status_code == 202
        import time
        for _ in range(50):
            if web.get("/angebote/mails/zahl", headers=ich).json()["entwuerfe"]:
                break
            time.sleep(0.1)
        mail = web.get("/angebote/mails", headers=ich).json()["mails"][0]
        assert web.get("/angebote/mails", headers=fremd).json()["mails"] == []
        assert web.put(f"/angebote/mails/{mail['id']}", json={"betreff": "B", "text": "T"}, headers=fremd).status_code == 404
        assert web.put(f"/angebote/mails/{mail['id']}", json={"betreff": "B", "text": ""}, headers=ich).status_code == 422
        assert web.put(f"/angebote/mails/{mail['id']}", json={"betreff": "B", "text": "T"}, headers=ich).status_code == 200
        assert web.post("/angebote/mails/freigeben", json={"mails": []}, headers=ich).status_code == 422
        assert web.post("/angebote/mails/freigeben", json={"mails": [mail["id"]]}, headers=ich).status_code == 403   # kein Gmail
        monkeypatch.setattr(anbindungen, "gmail_zugang", lambda konto, fach="": None)
        assert web.post(f"/angebote/mails/{mail['id']}/verwerfen", headers=ich).json() == {"status": "verworfen"}
        assert web.get("/angebote/mails/zahl", headers=ich).json()["entwuerfe"] == 0


async def _nichts():
    return None


def test_antworten_ansehen_und_erledigen(personen):
    with TestClient(app) as web:
        ich = kopf(web, "inhaber@nord.test")
        assert web.get("/angebote/mails/antworten", headers=ich).json() == []
        assert web.get("/angebote/mails/zahl", headers=ich).json()["antworten"] == 0
        assert web.post("/angebote/mails/antworten/00000000-0000-0000-0000-000000000000/erledigt", headers=ich).status_code == 404
        assert web.post("/angebote/mails/antworten/abrufen", headers=ich).status_code == 202
