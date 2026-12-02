import pytest
from fastapi.testclient import TestClient

from server.app import app


@pytest.fixture
def web(personen, monkeypatch):
    monkeypatch.setenv("DEMO_ANMELDUNG", "1")
    return TestClient(app)


def admin_kopf(web):
    return {"Authorization": f"Bearer {web.post('/demo/admin-anmelden').json()['schluessel']}"}


def firmen_kopf(web, email):
    antwort = web.post("/anmelden", json={"email": email, "passwort": "ein-langes-passwort"})
    return {"Authorization": f"Bearer {antwort.json()['schluessel']}"}


def test_admin_knopf_gibt_es_nur_in_der_test_umgebung(web, monkeypatch):
    monkeypatch.delenv("DEMO_ANMELDUNG")
    assert web.post("/demo/admin-anmelden").status_code == 404


def test_firmenkonten_kommen_nicht_auf_die_admin_seite(web):
    assert web.get("/admin/firmen").status_code == 401
    inhaber = firmen_kopf(web, "inhaber@nord.test")
    assert web.get("/admin/firmen", headers=inhaber).status_code == 401
    firma = web.get("/ich", headers=inhaber).json()["firma"]["id"]
    assert web.post(f"/admin/firmen/{firma}/status", json={"status": "aktiv"}, headers=inhaber).status_code == 401


def test_admin_schluessel_ist_kein_firmenzugang(web):
    assert web.get("/ich", headers=admin_kopf(web)).status_code == 401


def test_admin_sieht_alle_firmen_und_kann_sperren(web):
    admin = admin_kopf(web)
    liste = web.get("/admin/firmen", headers=admin).json()
    assert [f["name"] for f in liste] == ["Firma nord", "Firma sued"]
    inhaber = firmen_kopf(web, "inhaber@nord.test")
    nord = liste[0]["id"]
    assert web.post(f"/admin/firmen/{nord}/status", json={"status": "gesperrt"}, headers=admin).status_code == 200
    assert web.get("/ich", headers=inhaber).status_code == 403
    assert web.get("/ich", headers=firmen_kopf(web, "inhaber@sued.test")).status_code == 200
    assert web.post(f"/admin/firmen/{nord}/status", json={"status": "aktiv"}, headers=admin).status_code == 200
    assert web.get("/ich", headers=inhaber).status_code == 200


def test_falsche_eingaben(web):
    admin = admin_kopf(web)
    nord = web.get("/admin/firmen", headers=admin).json()[0]["id"]
    assert web.post(f"/admin/firmen/{nord}/status", json={"status": "kaputt"}, headers=admin).status_code == 422
    fehlt = "00000000-0000-0000-0000-000000000000"
    assert web.post(f"/admin/firmen/{fehlt}/status", json={"status": "aktiv"}, headers=admin).status_code == 404


def test_kostenbericht_nur_fuer_den_admin(web):
    assert web.get("/admin/kosten").status_code == 401
    assert web.get("/admin/kosten", headers=firmen_kopf(web, "inhaber@nord.test")).status_code == 401
    bericht = web.get("/admin/kosten", headers=admin_kopf(web)).json()
    assert bericht["nutzer"] == [] and len(bericht["preise"]) >= 4


def test_admin_abmelden(web):
    admin = admin_kopf(web)
    assert web.post("/admin/abmelden", headers=admin).status_code == 200
    assert web.get("/admin/firmen", headers=admin).status_code == 401


def test_admin_setzt_grenzen_und_sie_gelten_sofort(web):
    from server.kern import verbrauch

    admin = admin_kopf(web)
    nord = web.get("/admin/firmen", headers=admin).json()[0]["id"]
    verbrauch.buche(nord, ki_aufrufe=600, sprachminuten=10)
    assert web.post(f"/admin/firmen/{nord}/grenzen", json={"ki_aufrufe": 500, "sprachminuten": 60, "kosten_cent": 2000}, headers=admin).status_code == 200
    assert verbrauch.grenze_erreicht(nord, "ki_aufrufe") and not verbrauch.grenze_erreicht(nord, "sprachminuten")
    antwort = web.post(f"/admin/firmen/{nord}/grenzen", json={"ki_aufrufe": None, "sprachminuten": 300, "kosten_cent": 5000}, headers=admin)
    assert antwort.json() == {"sprachminuten": 300, "ki_aufrufe": None, "kosten_cent": 5000} and not verbrauch.grenze_erreicht(nord, "ki_aufrufe")
    v = web.get("/admin/firmen", headers=admin).json()[0]["verbrauch"]
    assert (v["ki_aufrufe"]["grenze"], v["sprachminuten"]["grenze"], v["kosten_cent"]["grenze"]) == (None, 300, 5000)
    assert web.post(f"/admin/firmen/{nord}/grenzen", json={"kosten_cent": -1}, headers=admin).status_code == 422
    assert web.post("/admin/firmen/00000000-0000-0000-0000-000000000000/grenzen", json={}, headers=admin).status_code == 404
    assert web.post(f"/admin/firmen/{nord}/grenzen", json={}, headers=firmen_kopf(web, "inhaber@nord.test")).status_code == 401


def test_mit_admin_passwort_gibt_es_keinen_zugang_ohne(web, monkeypatch):
    from server.kern import admin_wege

    admin_wege.admin_bremse.leere()
    assert web.get("/admin/zugang").json() == {"mit_passwort": False, "ohne_passwort": True}
    assert web.post("/admin/anmelden", json={"passwort": "egal"}).status_code == 404           # kein Passwort gesetzt: diesen Weg gibt es nicht
    monkeypatch.setenv("OBTRU_ADMIN_PASSWORT", "ein-sehr-langes-passwort")
    assert web.get("/admin/zugang").json() == {"mit_passwort": True, "ohne_passwort": False}
    assert web.post("/demo/admin-anmelden").status_code == 404                                   # der Knopf ohne Passwort ist zu
    assert web.post("/admin/anmelden", json={"passwort": "falsch"}).status_code == 401
    schluessel = web.post("/admin/anmelden", json={"passwort": "ein-sehr-langes-passwort"}).json()["schluessel"]
    assert web.get("/admin/firmen", headers={"Authorization": f"Bearer {schluessel}"}).status_code == 200
    assert web.get("/admin/firmen", headers=firmen_kopf(web, "inhaber@nord.test")).status_code == 401
    monkeypatch.setenv("DEMO_ANMELDUNG", "0")                                                    # in der echten Umgebung genauso erreichbar
    assert web.get("/admin/zugang").json() == {"mit_passwort": True, "ohne_passwort": False}
    assert web.post("/admin/anmelden", json={"passwort": "ein-sehr-langes-passwort"}).status_code == 200
    monkeypatch.setenv("OBTRU_ADMIN_PASSWORT", "kurz")
    assert web.post("/admin/anmelden", json={"passwort": "kurz"}).status_code == 503 and web.post("/demo/admin-anmelden").status_code == 404


def test_fehlversuche_am_admin_passwort_werden_je_herkunft_gebremst(web, monkeypatch):
    from server.kern import admin_wege

    admin_wege.admin_bremse.leere()
    monkeypatch.setenv("OBTRU_ADMIN_PASSWORT", "ein-sehr-langes-passwort")
    fremd, ich = {"X-Forwarded-For": "erfunden, 203.0.113.9"}, {"X-Forwarded-For": "198.51.100.7"}
    for _ in range(5):
        assert web.post("/admin/anmelden", json={"passwort": "geraten"}, headers=fremd).status_code == 401
    assert web.post("/admin/anmelden", json={"passwort": "ein-sehr-langes-passwort"}, headers=fremd).status_code == 429      # auch das richtige: Pause
    assert web.post("/admin/anmelden", json={"passwort": "geraten"}, headers={"X-Forwarded-For": "anders, 203.0.113.9"}).status_code == 429
    assert web.post("/admin/anmelden", json={"passwort": "ein-sehr-langes-passwort"}, headers=ich).status_code == 200        # andere Herkunft: nicht ausgesperrt
    admin_wege.admin_bremse.leere()



def test_anbieter_stand_nur_fuer_den_admin(web, monkeypatch):
    """Seit dem 02.12.2026: Auf der Admin-Seite steht, welcher Anbieter arbeitet und wo das Guthaben leer ist."""
    from server.anbieter import tuer as anbieter
    gerufen = []

    async def stand(frisch=False):
        gerufen.append(frisch)
        return [{"anbieter": "Anthropic", "wofuer": "KI-Modell", "lage": "leer", "text": "Das Guthaben ist aufgebraucht.", "guthaben": "leer",
                 "aufladen": "console.anthropic.com, Billing", "geprueft_am": "2026-12-02T03:00:00+00:00"}]

    monkeypatch.setattr(anbieter, "guthaben_stand", stand)
    assert web.get("/admin/anbieter").status_code == 401
    antwort = web.get("/admin/anbieter", headers=admin_kopf(web))
    assert antwort.status_code == 200 and antwort.json()[0]["lage"] == "leer" and "geheim" not in antwort.text
    web.get("/admin/anbieter?frisch=true", headers=admin_kopf(web))
    assert gerufen == [False, True]
