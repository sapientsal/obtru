from uuid import uuid4

from fastapi.testclient import TestClient

from server.app import app
from server.post import signaturen
from tests.post.hilfe import verbinde

web = TestClient(app)


def kopf(email):
    return {"Authorization": f"Bearer {web.post('/anmelden', json={'email': email, 'passwort': 'ein-langes-passwort'}).json()['schluessel']}"}


def test_ansehen_erkennen_bestaetigen(personen, monkeypatch):
    chef = personen["nord_inhaber"]
    fach = verbinde(monkeypatch, chef)
    ich = kopf("inhaber@nord.test")

    async def erkenne(konto, fach_):
        signaturen.merke(konto, fach_["id"], {"html": "<div>Salem Beispiel</div>", "text": "Salem Beispiel"}, [])
        return "vorschlag"

    monkeypatch.setattr(signaturen, "erkenne", erkenne)
    assert web.get("/post/signaturen", headers=ich).json()["signaturen"][0]["status"] == "offen"
    assert web.post(f"/post/signaturen/{fach['id']}", json={"an": True}, headers=ich).status_code == 409
    assert web.post(f"/post/signaturen/{fach['id']}/erkennen", headers=ich).json()["status"] == "vorschlag"
    assert web.post(f"/post/signaturen/{fach['id']}", json={"an": True}, headers=ich).json()["status"] == "bestaetigt"
    assert web.post(f"/post/signaturen/{fach['id']}", json={"an": False}, headers=ich).json()["status"] == "aus"
    assert web.post(f"/post/signaturen/{uuid4()}/erkennen", headers=ich).status_code == 404
    fremd = kopf("inhaber@sued.test")
    assert web.post(f"/post/signaturen/{fach['id']}/erkennen", headers=fremd).status_code == 404
