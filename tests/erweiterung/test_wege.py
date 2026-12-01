import json

from fastapi.testclient import TestClient

from server.app import app
from server.erweiterung import ablage, leitung, wege
from server.kern import protokoll


def kopf(web, email):
    return {"Authorization": f"Bearer {web.post('/anmelden', json={'email': email, 'passwort': 'ein-langes-passwort'}).json()['schluessel']}"}


def test_koppeln_ohne_abtippen_und_trennen(personen):
    wege.koppel_bremse.leere()
    web, chef = TestClient(app), personen["nord_inhaber"]
    ich, kollege = kopf(web, "inhaber@nord.test"), kopf(web, "mitarbeiter@nord.test")
    assert web.get("/erweiterung", headers=ich).json() == {"geraete": [], "verbunden": False, "wartet": 0}
    assert web.post("/erweiterung/kopplung").status_code == 401                                   # nur für Angemeldete
    code = web.post("/erweiterung/kopplung", headers=ich).json()["code"]
    assert web.post("/erweiterung/koppeln", json={"code": "erfunden-und-falsch"}).status_code == 401
    schluessel = web.post("/erweiterung/koppeln", json={"code": code, "name": "Chrome am Mac"}).json()["schluessel"]
    assert web.post("/erweiterung/koppeln", json={"code": code}).status_code == 401                # der Code gilt nur einmal
    assert ablage.geraet_zu(schluessel)["konto_id"] == chef["id"] and protokoll.lies(chef)[0]["aktion"] == "gekoppelt"
    geraete = web.get("/erweiterung", headers=ich).json()["geraete"]
    assert [g["name"] for g in geraete] == ["Chrome am Mac"] and "schluessel" not in str(geraete) and web.get("/erweiterung", headers=kollege).json()["geraete"] == []
    assert web.delete(f"/erweiterung/geraete/{geraete[0]['id']}", headers=kollege).status_code == 404
    assert web.delete(f"/erweiterung/geraete/{geraete[0]['id']}", headers=ich).json() == {"status": "getrennt"}
    for _ in range(5):
        web.post("/erweiterung/koppeln", json={"code": "geraten-geraten"})
    assert web.post("/erweiterung/koppeln", json={"code": "geraten-geraten"}).status_code == 429   # Raten wird gebremst
    wege.koppel_bremse.leere()


def test_leitung_der_erweiterung_oeffnet_seiten_und_holt_wartendes_nach(personen):
    web, chef = TestClient(app), personen["nord_inhaber"]
    ich = kopf(web, "inhaber@nord.test")
    assert web.post("/erweiterung/oeffnen", json={"adresse": "porsche.com"}, headers=ich).status_code == 409        # noch nichts gekoppelt
    schluessel = ablage.kopple(chef)
    assert web.post("/erweiterung/oeffnen", json={"adresse": "http://10.0.0.1"}, headers=ich).status_code == 422
    assert web.post("/erweiterung/oeffnen", json={"adresse": "porsche.com"}, headers=ich).json() == {"stand": "wartet", "adresse": "https://porsche.com/"}
    assert web.get("/erweiterung", headers=ich).json()["wartet"] == 1
    with web.websocket_connect("/erweiterung/leitung") as draht:
        draht.send_text(json.dumps({"schluessel": schluessel}))
        assert json.loads(draht.receive_text()) == {"art": "bereit"}
        auftrag = json.loads(draht.receive_text())                                       # was gewartet hat, kommt sofort
        assert (auftrag["art"], auftrag["adresse"]) == ("oeffne", "https://porsche.com/")
        draht.send_text(json.dumps({"nr": auftrag["nr"], "ok": True}))
        draht.send_text(json.dumps({"art": "ping"}))
        assert json.loads(draht.receive_text()) == {"art": "pong"}
        assert web.get("/erweiterung", headers=ich).json() == {"geraete": web.get("/erweiterung", headers=ich).json()["geraete"], "verbunden": True, "wartet": 0}
    assert not leitung.verbunden(chef)


def test_leitung_ohne_gueltigen_schluessel_wird_geschlossen(personen):
    web = TestClient(app)
    with web.websocket_connect("/erweiterung/leitung") as draht:
        draht.send_text(json.dumps({"schluessel": "erfunden"}))
        try:
            draht.receive_text()
            geschlossen = False
        except Exception:
            geschlossen = True
    assert geschlossen and leitung._verbunden == {}


def test_lesen_ueber_die_app(personen, monkeypatch):
    web = TestClient(app)
    ich = kopf(web, "inhaber@nord.test")
    assert web.post("/erweiterung/lesen", json={}).status_code == 401
    assert web.post("/erweiterung/lesen", json={"adresse": "http://10.0.0.1"}, headers=ich).status_code == 422
    assert web.post("/erweiterung/lesen", json={}, headers=ich).json() == {"stand": "getrennt"}              # kein Chrome verbunden
    gewollt = []

    async def hole(konto, adresse=None):
        gewollt.append(adresse)
        return {"stand": "gelesen", "seite": {"adresse": "https://porsche.com/911", "titel": "911", "text": "ab 128.700 €" if adresse else ""}}

    async def beantworte(konto, frage, seite, vorher=None):
        if "Panne" in frage:
            raise wege.anbieter.AnbieterFehler("Arbeitskopf: aus")
        if "Grenze" in frage:
            raise wege.lesen.GrenzeErreicht("Die KI-Aufrufe dieses Monats sind aufgebraucht")
        return {"antwort": f"{frage} Ab 128.700 Euro.", "steht_auf_der_seite": True}

    monkeypatch.setattr(wege.lesen, "hole", hole)
    monkeypatch.setattr(wege.lesen, "beantworte", beantworte)
    antwort = web.post("/erweiterung/lesen", json={"adresse": "porsche.com/911", "frage": "Preis?"}, headers=ich).json()
    assert antwort == {"stand": "gelesen", "adresse": "https://porsche.com/911", "titel": "911", "zeichen": 12, "antwort": "Preis? Ab 128.700 Euro.",
                       "steht_auf_der_seite": True} and gewollt == ["https://porsche.com/911"]
    assert "128.700 €" not in str(antwort)                                                           # der Seitentext selbst geht nicht an die App
    assert web.post("/erweiterung/lesen", json={}, headers=ich).json()["antwort"] == "Die Seite zeigt keinen lesbaren Text."
    assert web.post("/erweiterung/lesen", json={"adresse": "porsche.com", "frage": "Grenze"}, headers=ich).status_code == 429
    assert web.post("/erweiterung/lesen", json={"adresse": "porsche.com", "frage": "Panne"}, headers=ich).status_code == 502
