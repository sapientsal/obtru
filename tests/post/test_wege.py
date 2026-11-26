import pytest
from fastapi.testclient import TestClient

from server.anbieter import tuer as anbieter
from server.anbindungen import verbindung
from server.app import app
from server.kern import tresor
from server.post import ablage, abruf, probe, wege
from tests.post.hilfe import mail


@pytest.fixture
def web(personen, monkeypatch):
    monkeypatch.setenv("OBTRU_TRESOR_SCHLUESSEL", tresor.neuer_schluessel())
    wege._zuletzt.clear()
    return TestClient(app)


def kopf(web, email):
    antwort = web.post("/anmelden", json={"email": email, "passwort": "ein-langes-passwort"})
    return {"Authorization": f"Bearer {antwort.json()['schluessel']}"}


def test_ueberblick_nur_mit_verbundenem_postfach(web, personen):
    ich, chef = kopf(web, "inhaber@nord.test"), personen["nord_inhaber"]
    assert web.get("/post").status_code == 401 and web.get("/post", headers=ich).json() == {"verbunden": False}
    verbindung.speichere(chef, "outlook", "Salem", "salem@unfold.test", {"zugang": "zu", "erneuerung": "er", "laeuft_ab": 2e9})
    ablage.speichere_mails(chef, [mail("frage", faden="f1", vor_tagen=3, offen=True)])
    stand = web.get("/post", headers=ich).json()
    assert stand["verbunden"] and stand["email"] == "salem@unfold.test" and len(stand["heute"]) == 10
    assert stand["mails_warten_auf_antwort"][0]["von"] == "Herr Brandt" and stand["termine"] == []
    assert web.get("/post", headers=kopf(web, "mitarbeiter@nord.test")).json() == {"verbunden": False}


def test_jetzt_abrufen_und_probe(web, monkeypatch):
    ich, antworten = kopf(web, "inhaber@nord.test"), [None, anbieter.AnbieterFehler("Microsoft 503"), {"mails": 2, "termine": 1}]

    async def rufe_ab(konto):
        antwort = antworten.pop(0)
        if isinstance(antwort, Exception):
            raise antwort
        return antwort

    monkeypatch.setattr(abruf, "rufe_ab", rufe_ab)
    assert web.post("/post/abrufen", headers=ich).status_code == 409
    assert web.post("/post/abrufen", headers=ich).status_code == 429
    wege._zuletzt.clear()
    assert web.post("/post/abrufen", headers=ich).status_code == 502
    wege._zuletzt.clear()
    assert web.post("/post/abrufen", headers=ich).json() == {"mails": 2, "termine": 1}

    async def pruefe_alle():
        return {"bestanden": 8, "anzahl": 8, "faelle": []}

    monkeypatch.setattr(probe, "pruefe_alle", pruefe_alle)
    monkeypatch.delenv("DEMO_ANMELDUNG", raising=False)
    assert web.post("/post/probe", headers=ich).status_code == 403
    monkeypatch.setenv("DEMO_ANMELDUNG", "1")
    assert web.post("/post/probe", headers=ich).json()["bestanden"] == 8
