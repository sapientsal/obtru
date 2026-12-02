from fastapi.testclient import TestClient

from server.app import app
from server.rueckmeldung import ablage


def test_eigene_liste_und_abruf_nur_mit_admin_zugang(personen, monkeypatch):
    monkeypatch.setenv("DEMO_ANMELDUNG", "1")
    web, chef = TestClient(app), personen["nord_inhaber"]
    kopf = lambda email: {"Authorization": f"Bearer {web.post('/anmelden', json={'email': email, 'passwort': 'ein-langes-passwort'}).json()['schluessel']}"}  # noqa: E731
    ich = kopf("inhaber@nord.test")
    assert web.get("/rueckmeldungen").status_code == 401 and web.get("/rueckmeldungen", headers=ich).json() == {"testphase": False, "liste": []}
    for pfad in ("/admin/rueckmeldungen",):
        assert web.get(pfad).status_code == 401 and web.get(pfad, headers=ich).status_code in (401, 403)      # ein normales Konto kommt nicht hinein
    assert web.post("/admin/testphase", json={"email": "inhaber@nord.test"}, headers=ich).status_code in (401, 403)
    admin = {"Authorization": f"Bearer {web.post('/demo/admin-anmelden').json()['schluessel']}"}
    assert web.post("/admin/testphase", json={}, headers=admin).status_code == 422
    assert web.post("/admin/testphase", json={"email": "inhaber@nord.test"}, headers=admin).json() == {"konten": 1, "an": True}
    nummer = str(ablage.speichere(chef, "Du redest zu viel", {"gespraech": []}))
    eigene = web.get("/rueckmeldungen", headers=ich).json()
    assert eigene["testphase"] is True and eigene["liste"][0]["text"] == "Du redest zu viel" and "ausschnitt" not in eigene["liste"][0]
    alle = web.get("/admin/rueckmeldungen", headers=admin).json()
    assert alle[0]["id"] == nummer and alle[0]["person"] and alle[0]["ausschnitt"] == {"gespraech": []}
    assert web.post(f"/admin/rueckmeldungen/{nummer}", json={"status": "quatsch"}, headers=admin).status_code == 422
    assert web.post(f"/admin/rueckmeldungen/{nummer}", json={"status": "gesehen", "notiz": "nachgestellt"}, headers=admin).json() == {"status": "gesehen"}
    assert web.get("/admin/rueckmeldungen?status=neu", headers=admin).json() == []
    assert web.delete(f"/rueckmeldungen/{nummer}", headers=kopf("mitarbeiter@nord.test")).status_code == 404
    assert web.delete(f"/rueckmeldungen/{nummer}", headers=ich).json() == {"status": "geloescht"}
