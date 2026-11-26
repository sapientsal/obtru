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
