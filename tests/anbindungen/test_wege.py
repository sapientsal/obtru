import pytest
from fastapi.testclient import TestClient

from server.app import app


@pytest.fixture
def web(personen):
    return TestClient(app)


def kopf(web, email):
    antwort = web.post("/anmelden", json={"email": email, "passwort": "ein-langes-passwort"})
    return {"Authorization": f"Bearer {antwort.json()['schluessel']}"}


def test_ansehen_und_schalten(web):
    chef, mitarbeiter = kopf(web, "inhaber@nord.test"), kopf(web, "mitarbeiter@nord.test")
    assert web.get("/anbindungen").status_code == 401
    stand = web.get("/anbindungen", headers=mitarbeiter).json()
    assert stand["darf_schalten"] is False and [a["id"] for a in stand["anbindungen"]][0] == "meeting_vor_ort"
    assert web.put("/anbindungen/meeting_vor_ort", json={"an": False}, headers=mitarbeiter).status_code == 403
    assert web.put("/anbindungen/erfunden", json={"an": True}, headers=chef).status_code == 422
    assert web.put("/anbindungen/meeting_teilnehmer", json={"an": True}, headers=chef).status_code == 422
    assert web.put("/anbindungen/meeting_vor_ort", json={"an": False}, headers=chef).json() == {"eingeschaltet": False}
    stand = web.get("/anbindungen", headers=mitarbeiter).json()["anbindungen"]
    assert next(a for a in stand if a["id"] == "meeting_vor_ort")["eingeschaltet"] is False
    assert web.get("/anbindungen", headers=chef).json()["darf_schalten"] is True
    assert web.get("/protokoll", headers=chef).json()[0]["aktion"] == "ausgeschaltet"


def test_outlook_verbinden_rueckweg_und_trennen(web, personen, monkeypatch):
    from server.anbieter import tuer as anbieter
    from server.anbindungen import outlook, verbindung, wege
    from server.kern import tresor

    chef = kopf(web, "inhaber@nord.test")
    assert web.get("/anbindungen", headers=chef).json()["outlook_eingerichtet"] is False
    assert web.post("/anbindungen/outlook/verbinden", headers=chef).status_code == 409
    monkeypatch.setenv("OBTRU_TRESOR_SCHLUESSEL", tresor.neuer_schluessel())
    monkeypatch.setenv("MICROSOFT_CLIENT_ID", "app-123")
    monkeypatch.setenv("MICROSOFT_CLIENT_SECRET", "geheim")
    adresse = web.post("/anbindungen/outlook/verbinden", headers=chef).json()["adresse"]
    zustand = __import__("urllib.parse").parse.parse_qs(__import__("urllib.parse").parse.urlsplit(adresse).query)["state"][0]

    async def tausche_code(code, rueckweg):
        if code != "richtig":
            raise anbieter.AnbieterFehler("Microsoft: invalid_grant")
        return {"zugang": "zu", "erneuerung": "er", "laeuft_ab": 2000000000.0}

    async def profil(zugang):
        return {"name": "Salem", "email": "salem@unfold.test"}

    monkeypatch.setattr(anbieter.microsoft, "tausche_code", tausche_code)
    monkeypatch.setattr(anbieter.microsoft, "profil", profil)
    ziel = lambda **werte: web.get("/anbindungen/outlook/rueckweg", params=werte, follow_redirects=False).headers["location"]   # noqa: E731
    assert ziel(error="access_denied").endswith("ergebnis=abgebrochen")
    assert ziel(code="falsch", state=zustand).endswith("ergebnis=fehler")
    assert ziel(code="richtig", state="erfunden").endswith("ergebnis=fehler")
    assert ziel(code="richtig", state=zustand) == "https://obtru.unfovia.com/?anbindung=outlook&ergebnis=verbunden"
    stand = web.get("/anbindungen", headers=chef).json()
    assert stand["verbindungen"]["outlook"]["email"] == "salem@unfold.test" and "marken" not in stand["verbindungen"]["outlook"]
    assert next(a for a in stand["anbindungen"] if a["id"] == "outlook")["persoenlich"] is True
    assert web.get("/anbindungen", headers=kopf(web, "mitarbeiter@nord.test")).json()["verbindungen"] == {}
    aufgeraeumt = []
    monkeypatch.setattr(wege, "_bei_trennen", [lambda konto, adapter: aufgeraeumt.append((konto["email"], adapter))])
    assert web.delete("/anbindungen/outlook", headers=kopf(web, "mitarbeiter@nord.test")).status_code == 404
    assert web.delete("/anbindungen/outlook", headers=chef).json() == {"status": "getrennt"}
    assert aufgeraeumt == [("inhaber@nord.test", "outlook")] and verbindung.stand(personen["nord_inhaber"]) == {}
