from datetime import date

import pytest
from fastapi.testclient import TestClient

from server.anbieter import tuer as anbieter
from server.app import app
from server.hinweise import ablage, erkennen, probe, wege


@pytest.fixture
def web(personen):
    wege._zuletzt.clear()
    return TestClient(app)


def kopf(web, email):
    antwort = web.post("/anmelden", json={"email": email, "passwort": "ein-langes-passwort"})
    return {"Authorization": f"Bearer {antwort.json()['schluessel']}"}


def test_ansehen_und_wegraeumen(web, personen):
    ich, anderer = kopf(web, "inhaber@nord.test"), kopf(web, "mitarbeiter@nord.test")
    ablage.ersetze(personen["nord_inhaber"], date(2026, 11, 26), [{"art": "wartet", "titel": "Zusage wartet", "text": "WOBCOM."}])
    assert web.get("/hinweise").status_code == 401
    hinweis = web.get("/hinweise", headers=ich).json()["hinweise"][0]
    assert (hinweis["titel"], hinweis["art"], hinweis["stichtag"]) == ("Zusage wartet", "wartet", "2026-11-26")
    assert web.get("/hinweise", headers=anderer).json()["hinweise"] == []
    assert web.post(f"/hinweise/{hinweis['id']}/weg", headers=anderer).status_code == 404
    assert web.post(f"/hinweise/{hinweis['id']}/weg", headers=ich).json() == {"status": "weg"}
    assert web.get("/hinweise", headers=ich).json()["hinweise"] == []
    assert web.post(f"/hinweise/{hinweis['id']}/weg", headers=ich).status_code == 404


def test_neu_pruefen_mit_pause_und_probe(web, monkeypatch):
    ich, aufrufe = kopf(web, "inhaber@nord.test"), []

    async def erzeuge(konto):
        aufrufe.append(konto["email"])
        if len(aufrufe) == 1:
            raise anbieter.AnbieterFehler("Arbeitskopf: nicht erreichbar")
        return 2

    monkeypatch.setattr(erkennen, "erzeuge", erzeuge)
    assert web.post("/hinweise/pruefen", headers=ich).status_code == 502
    assert web.post("/hinweise/pruefen", headers=ich).json() == {"hinweise": 2}          # nach einem Fehler gleich wieder möglich
    assert web.post("/hinweise/pruefen", headers=ich).status_code == 429 and len(aufrufe) == 2

    async def pruefe_alle():
        return {"bestanden": 10, "anzahl": 10, "faelle": []}

    monkeypatch.setattr(probe, "pruefe_alle", pruefe_alle)
    monkeypatch.delenv("DEMO_ANMELDUNG", raising=False)
    assert web.post("/hinweise/probe", headers=ich).status_code == 403
    monkeypatch.setenv("DEMO_ANMELDUNG", "1")
    assert web.post("/hinweise/probe", headers=ich).json()["bestanden"] == 10
