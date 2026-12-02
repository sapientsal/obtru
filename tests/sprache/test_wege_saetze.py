import pytest
from fastapi.testclient import TestClient

from server.app import app
from server.sprache import testlauf

TON = bytes(6400)


@pytest.fixture
def web(personen, monkeypatch):
    monkeypatch.setenv("DEMO_ANMELDUNG", "1")
    return TestClient(app)


def kopf(web, email="inhaber@nord.test"):
    antwort = web.post("/anmelden", json={"email": email, "passwort": "ein-langes-passwort"})
    return {"Authorization": f"Bearer {antwort.json()['schluessel']}"}


def test_satz_einsprechen_anhoeren_loeschen(web):
    ich = kopf(web)
    liste = web.get("/sprache/testsaetze", headers=ich).json()
    assert len(liste) >= 20 and not liste[0]["aufgenommen"]
    assert web.put("/sprache/testsaetze/1/aufnahme", content=TON, headers=ich).json() == {"status": "gespeichert", "sekunden": 0.2}
    assert web.get("/sprache/testsaetze", headers=ich).json()[0]["aufgenommen"]
    assert web.get("/sprache/testsaetze/1/aufnahme", headers=ich).content == TON
    assert web.get("/sprache/testsaetze/2/aufnahme", headers=ich).status_code == 404
    assert web.get("/sprache/testsaetze/1/aufnahme", headers=kopf(web, "inhaber@sued.test")).status_code == 404
    assert web.put("/sprache/testsaetze/1/aufnahme", content=b"x", headers=ich).status_code == 422
    assert web.delete("/sprache/testsaetze/aufnahmen", headers=ich).json() == {"geloescht": 1}


def test_ohne_anmeldung_und_ausserhalb_der_test_umgebung(web, monkeypatch):
    assert web.get("/sprache/testsaetze").status_code == 401
    ich = kopf(web)
    monkeypatch.delenv("DEMO_ANMELDUNG")
    assert web.put("/sprache/testsaetze/1/aufnahme", content=TON, headers=ich).status_code == 403
    assert web.post("/sprache/testlaeufe", headers=ich).status_code == 403


def test_testlauf_starten_und_auflisten(web, monkeypatch):
    gestartet = []
    monkeypatch.setattr(testlauf, "starte", lambda konto, einstellungen: gestartet.append(einstellungen) or "lauf-1")
    ich = kopf(web)
    web.put("/sprache/wahl", json={"stimme": "s1"}, headers=ich)
    assert web.post("/sprache/testlaeufe", headers=ich).json() == {"id": "lauf-1"}
    assert gestartet == [{"stimme": "s1"}]
    assert web.get("/sprache/testlaeufe", headers=ich).json() == {"laeufe": [], "reihen": []}
    monkeypatch.setattr(testlauf, "starte_reihe", lambda konto, basis: gestartet.append(("reihe", basis)) or "reihe-1")
    assert web.post("/sprache/testreihen", headers=ich).json() == {"reihe": "reihe-1"}
    assert gestartet[-1] == ("reihe", {"stimme": "s1"})


def test_testlauf_ohne_aufnahmen_wird_abgelehnt(web):
    antwort = web.post("/sprache/testlaeufe", headers=kopf(web))
    assert antwort.status_code == 409 and "noch kein Satz" in antwort.json()["detail"]


def test_pruefsatz_fuers_gespraech_nur_fuer_die_leitung(personen, monkeypatch):
    from fastapi.testclient import TestClient

    from server.app import app
    from server.sprache import pruefsatz, wege_saetze
    web = TestClient(app)
    kopf = lambda email: {"Authorization": f"Bearer {web.post('/anmelden', json={'email': email, 'passwort': 'ein-langes-passwort'}).json()['schluessel']}"}   # noqa: E731
    ich, kollege = kopf("inhaber@nord.test"), kopf("mitarbeiter@nord.test")
    assert web.get("/sprache/pruefsatz/stand", headers=kollege).status_code == 403 and web.post("/sprache/pruefsatz", headers=kollege).status_code == 403
    stand = web.get("/sprache/pruefsatz/stand", headers=ich).json()
    assert stand["faelle"] >= 20 and stand["kategorien"]["hoeren"] == "Hören"
    gestartet = []
    monkeypatch.setattr(pruefsatz, "starte", lambda konto: not gestartet and not gestartet.append(konto["id"]))
    assert web.post("/sprache/pruefsatz", headers=ich).status_code == 200 and web.post("/sprache/pruefsatz", headers=ich).status_code == 409
    monkeypatch.setattr(wege_saetze, "grenze_erreicht", lambda firma, art: True)
    assert web.post("/sprache/pruefsatz", headers=ich).status_code == 429
