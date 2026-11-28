"""Der Nachweis über die Adressen des Servers, so wie die Web-App sie benutzt."""

import pytest
from fastapi.testclient import TestClient

from server.app import app
from server.kern import demo, firmen, konten

PASSWORT = "ein-langes-passwort"


@pytest.fixture
def web(db, monkeypatch):
    monkeypatch.delenv("DEMO_ANMELDUNG", raising=False)
    for kurz in ("nord", "sued"):
        firma = firmen.lege_firma_an(f"Firma {kurz}")
        konten.lege_konto_an(firma, f"inhaber@{kurz}.test", f"Inhaber {kurz}", "inhaber", PASSWORT)
        konten.lege_konto_an(firma, f"mitarbeiter@{kurz}.test", f"Mitarbeiter {kurz}", "mitarbeiter", PASSWORT)
    return TestClient(app)


def kopf(web, email):
    antwort = web.post("/anmelden", json={"email": email, "passwort": PASSWORT})
    assert antwort.status_code == 200
    return {"Authorization": f"Bearer {antwort.json()['schluessel']}"}


def test_falsches_passwort_und_unbekannte_email_sehen_gleich_aus(web):
    falsch = web.post("/anmelden", json={"email": "inhaber@nord.test", "passwort": "falsch-falsch"})
    unbekannt = web.post("/anmelden", json={"email": "niemand@nord.test", "passwort": PASSWORT})
    assert falsch.status_code == unbekannt.status_code == 401
    assert falsch.json() == unbekannt.json()


def test_ohne_anmeldung_gibt_es_nichts(web):
    assert web.get("/ich").status_code == 401
    assert web.get("/kollegen").status_code == 401


def test_zwei_firmen_sehen_nur_ihre_eigenen_leute(web):
    nord = web.get("/kollegen", headers=kopf(web, "inhaber@nord.test")).json()
    sued = web.get("/kollegen", headers=kopf(web, "inhaber@sued.test")).json()
    assert sorted(k["email"] for k in nord) == ["inhaber@nord.test", "mitarbeiter@nord.test"]
    assert sorted(k["email"] for k in sued) == ["inhaber@sued.test", "mitarbeiter@sued.test"]
    assert web.get("/ich", headers=kopf(web, "inhaber@nord.test")).json()["firma"]["name"] == "Firma nord"


def test_mitarbeiter_sieht_nur_sich(web):
    liste = web.get("/kollegen", headers=kopf(web, "mitarbeiter@nord.test")).json()
    assert [k["email"] for k in liste] == ["mitarbeiter@nord.test"]


def test_nach_dem_abmelden_gilt_der_schluessel_nicht_mehr(web):
    anmeldung = kopf(web, "inhaber@nord.test")
    assert web.post("/abmelden", headers=anmeldung).status_code == 200
    assert web.get("/ich", headers=anmeldung).status_code == 401


def test_gesperrte_firma_kommt_nicht_rein_die_andere_schon(web):
    anmeldung = kopf(web, "inhaber@nord.test")
    firma = konten.finde_fuer_anmeldung("inhaber@nord.test")["firma_id"]
    firmen.setze_status(firma, "gesperrt")
    assert web.get("/ich", headers=anmeldung).status_code == 403
    gesperrt = web.post("/anmelden", json={"email": "inhaber@nord.test", "passwort": PASSWORT})
    assert gesperrt.status_code == 403 and "gesperrt" in gesperrt.json()["detail"]
    assert web.get("/ich", headers=kopf(web, "inhaber@sued.test")).status_code == 200


def test_demo_anmeldung_ist_ausgeschaltet_wenn_nicht_gewuenscht(web):
    demo.richte_ein()
    assert web.get("/demo/konten").json() == []
    assert web.post("/demo/anmelden", json={"email": "inhaber@nord.obtru.test"}).status_code == 404


def test_demo_anmeldung_in_der_test_umgebung(web, monkeypatch):
    monkeypatch.setenv("DEMO_ANMELDUNG", "1")
    demo.richte_ein()
    assert len(web.get("/demo/konten").json()) == 12
    antwort = web.post("/demo/anmelden", json={"email": "inhaber@nord.obtru.test"})
    assert antwort.json()["konto"]["rolle"] == "inhaber"
    assert web.post("/demo/anmelden", json={"email": "inhaber@nord.test"}).status_code == 404
    abgelaufen = web.post("/demo/anmelden", json={"email": "inhaber@abgelaufen.obtru.test"})
    assert abgelaufen.status_code == 403 and "abgelaufen" in abgelaufen.json()["detail"]


def test_anmelden_und_abmelden_stehen_im_protokoll(web):
    web.post("/anmelden", json={"email": "inhaber@nord.test", "passwort": "falsch-falsch"})
    anmeldung = kopf(web, "inhaber@nord.test")
    eintraege = web.get("/protokoll", headers=anmeldung).json()
    assert [(e["aktion"], e["ergebnis"]) for e in eintraege] == [("anmeldung", "ok"), ("anmeldung", "abgelehnt")]
    assert web.get("/protokoll", headers=kopf(web, "inhaber@sued.test")).json()[0]["aktion"] == "anmeldung"
    assert len(web.get("/protokoll", headers=kopf(web, "inhaber@sued.test")).json()) == 2


def test_passwort_raten_wird_gebremst(web):
    for _ in range(5):
        assert web.post("/anmelden", json={"email": "inhaber@nord.test", "passwort": "falsch-falsch"}).status_code == 401
    gebremst = web.post("/anmelden", json={"email": "Inhaber@nord.test", "passwort": PASSWORT})
    assert gebremst.status_code == 429
    assert web.post("/anmelden", json={"email": "inhaber@sued.test", "passwort": PASSWORT}).status_code == 200
