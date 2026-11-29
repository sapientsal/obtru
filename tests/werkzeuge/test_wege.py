from fastapi.testclient import TestClient

from server.app import app


def kopf(web):
    antwort = web.post("/anmelden", json={"email": "inhaber@nord.test", "passwort": "ein-langes-passwort"})
    return {"Authorization": f"Bearer {antwort.json()['schluessel']}"}


def test_liste_zeigt_die_form_jedes_werkzeugs(personen, mit_vorlage):
    web = TestClient(app)
    assert web.get("/werkzeuge").status_code == 401
    liste = web.get("/werkzeuge", headers=kopf(web)).json()
    assert [w["name"] for w in liste] == ["mail_senden", "termin_eintragen", "vorlage"]
    assert liste[2] == {
        "name": "vorlage", "art": "ausfuehren", "braucht_freigabe": True,
        "beschreibung": "Probe-Werkzeug: tut so, als würde es eine Nachricht senden.",
    }
    assert liste[0]["art"] == "ausfuehren" and liste[0]["braucht_freigabe"] is True


def test_unbekanntes_werkzeug_gibt_404(personen, mit_vorlage):
    web = TestClient(app)
    assert web.post("/werkzeuge/gibt_es_nicht", json={}, headers=kopf(web)).status_code == 404
