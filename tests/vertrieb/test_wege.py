from datetime import date

from fastapi.testclient import TestClient

from server.app import app
from server.vertrieb import ablage, erfassen


def kopf(web, email):
    antwort = web.post("/anmelden", json={"email": email, "passwort": "ein-langes-passwort"})
    return {"Authorization": f"Bearer {antwort.json()['schluessel']}"}


def test_kennzahlen_ansehen_und_jetzt_erfassen(personen, monkeypatch):
    web = TestClient(app)
    ich = kopf(web, "inhaber@nord.test")
    assert web.get("/vertrieb/kennzahlen", headers=ich).json() == {"kennzahlen": {}, "zuletzt_erfasst": None}
    ablage.speichere(personen["nord_inhaber"], [{"schluessel": "vertraege_tag", "tag": date(2026, 11, 26), "wert": 15}])
    assert web.get("/vertrieb/kennzahlen", headers=ich).json()["kennzahlen"]["vertraege_tag"]["wert"] == 15
    assert web.get("/vertrieb/kennzahlen", headers=kopf(web, "mitarbeiter@nord.test")).json()["kennzahlen"] == {}

    async def erfasse(konto, erzwingen=False):
        return {"status": "erfasst", "anzahl": 3, "erzwungen": erzwingen}

    monkeypatch.setattr(erfassen, "erfasse", erfasse)
    assert web.post("/vertrieb/erfassen", headers=ich).json() == {"status": "erfasst", "anzahl": 3, "erzwungen": True}


def test_probe_nur_in_der_test_umgebung(personen, monkeypatch):
    from server.vertrieb import probe, wege

    web = TestClient(app)
    ich = kopf(web, "inhaber@nord.test")

    async def pruefe():
        return {"bestanden": True}

    monkeypatch.setattr(probe, "pruefe", pruefe)
    monkeypatch.setattr(wege, "demo_anmeldung", lambda: True)
    assert web.post("/vertrieb/probe", headers=ich).json() == {"bestanden": True}
    monkeypatch.setattr(wege, "demo_anmeldung", lambda: False)
    assert web.post("/vertrieb/probe", headers=ich).status_code == 403
