from fastapi.testclient import TestClient

from server.app import app
from tests.mitteilungen.conftest import abo


def kopf(web, email):
    antwort = web.post("/anmelden", json={"email": email, "passwort": "ein-langes-passwort"})
    return {"Authorization": f"Bearer {antwort.json()['schluessel']}"}


def test_geraet_einstellungen_probe(personen, mit_tresor, push):
    web = TestClient(app)
    ich = kopf(web, "inhaber@nord.test")
    stand = web.get("/mitteilungen", headers=ich).json()
    assert len(stand["schluessel"]) == 87 and stand["geraete"] == [] and "briefing" in stand["arten"]
    assert web.post("/mitteilungen/probe", headers=ich).status_code == 409
    assert web.post("/mitteilungen/abo", json={**abo(1), "endpunkt": "http://unsicher.test/x"}, headers=ich).status_code == 422
    assert web.post("/mitteilungen/abo", json=abo(1), headers=ich).status_code == 201
    assert web.post("/mitteilungen/probe", headers=ich).json() == {"status": "gesendet"}
    assert push[0][0][1]["titel"] == "Obtru meldet sich"
    assert web.put("/mitteilungen/einstellungen", json={"aus": ["fehler"], "ruhe_ab": 22, "ruhe_bis": 6}, headers=ich).json()["aus"] == ["fehler"]
    stand = web.get("/mitteilungen", headers=ich).json()
    assert [g["geraet"] for g in stand["geraete"]] == ["iPhone 1"] and stand["letzte"][0]["art"] == "probe"
    assert web.post("/mitteilungen/abo/weg", json=abo(1), headers=ich).status_code == 200
    assert web.post("/mitteilungen/abo/weg", json=abo(1), headers=ich).status_code == 404


def test_ohne_tresor_kein_schluessel(personen, monkeypatch):
    from server.mitteilungen import schluessel
    monkeypatch.delenv("OBTRU_TRESOR_SCHLUESSEL", raising=False)
    schluessel.vergiss()
    web = TestClient(app)
    assert web.get("/mitteilungen", headers=kopf(web, "inhaber@nord.test")).json()["schluessel"] is None
