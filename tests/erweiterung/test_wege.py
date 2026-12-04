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
    assert web.get("/erweiterung", headers=ich).json() == {"geraete": [], "verbunden": False, "wartet": 0, "aufgabe": None, "allein": []}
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
        assert json.loads(draht.receive_text()) == {"art": "stand", "aufgabe": None}     # die Seitenleiste erfährt gleich, was läuft
        auftrag = json.loads(draht.receive_text())                                       # was gewartet hat, kommt sofort
        assert (auftrag["art"], auftrag["adresse"]) == ("oeffne", "https://porsche.com/")
        draht.send_text(json.dumps({"nr": auftrag["nr"], "ok": True}))
        draht.send_text(json.dumps({"art": "ping"}))
        assert json.loads(draht.receive_text()) == {"art": "pong"}
        assert web.get("/erweiterung", headers=ich).json() == {"geraete": web.get("/erweiterung", headers=ich).json()["geraete"], "verbunden": True, "wartet": 0, "aufgabe": None, "allein": []}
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
    assert web.post("/erweiterung/lesen", json={}, headers=ich).json() == {"stand": "getrennt", "schritte": []}        # kein Chrome verbunden
    gewollt = []

    async def erledige(konto, frage, adresse=None, vorher=None):
        gewollt.append(adresse)
        if "Panne" in frage:
            raise wege.anbieter.AnbieterFehler("Arbeitskopf: aus")
        if "Grenze" in frage:
            raise wege.schritte.GrenzeErreicht("Die KI-Aufrufe dieses Monats sind aufgebraucht")
        if adresse is None:
            return {"stand": "leer", "adresse": "https://porsche.com/", "schritte": []}
        return {"stand": "gelesen", "adresse": "https://porsche.com/911", "titel": "911", "schritte": ["„911“ geöffnet (porsche.com)"],
                "steht_auf_der_seite": True, "antwort": f"{frage} Ab 128.700 Euro."}

    monkeypatch.setattr(wege.schritte, "erledige", erledige)
    antwort = web.post("/erweiterung/lesen", json={"adresse": "porsche.com/911", "frage": "Preis?"}, headers=ich).json()
    assert antwort["antwort"] == "Preis? Ab 128.700 Euro." and antwort["schritte"] == ["„911“ geöffnet (porsche.com)"] and gewollt == ["https://porsche.com/911"]
    assert "text" not in antwort                                                                     # der Seitentext selbst geht nicht an die App
    assert web.post("/erweiterung/lesen", json={}, headers=ich).json()["antwort"] == "Die Seite zeigt keinen lesbaren Text."
    assert web.post("/erweiterung/lesen", json={"adresse": "porsche.com", "frage": "Grenze"}, headers=ich).status_code == 429
    assert web.post("/erweiterung/lesen", json={"adresse": "porsche.com", "frage": "Panne"}, headers=ich).status_code == 502


def test_aufgabe_antwort_stopp_und_websites(personen, monkeypatch):
    web = TestClient(app)
    ich, kollege = kopf(web, "inhaber@nord.test"), kopf(web, "mitarbeiter@nord.test")
    assert web.post("/erweiterung/aufgabe", json={"text": "Such auf Airbnb"}).status_code == 401
    assert web.post("/erweiterung/aufgabe", json={"text": "Such auf Airbnb"}, headers=ich).status_code == 409                    # kein Chrome verbunden
    assert web.post("/erweiterung/aufgabe", json={"text": "Such", "adresse": "http://10.0.0.1"}, headers=ich).status_code == 422
    gestartet = []
    monkeypatch.setattr(wege.aufgaben, "starte", lambda konto, text, adresse=None: gestartet.append((text, adresse)) or ("laeuft" if "zwei" in text else ""))
    assert web.post("/erweiterung/aufgabe", json={"text": "Such auf Airbnb", "adresse": "airbnb.de"}, headers=ich).json() == {"aufgabe": None}
    assert gestartet == [("Such auf Airbnb", "https://airbnb.de/")]
    assert web.post("/erweiterung/aufgabe", json={"text": "Aufgabe zwei"}, headers=ich).status_code == 409
    assert web.post("/erweiterung/antwort", json={"wert": "ja"}, headers=ich).status_code == 409                                  # nichts offen
    assert web.post("/erweiterung/stopp", headers=ich).json() == {"gestoppt": False}
    assert web.put("/erweiterung/websites", json={"bereich": "https://www.airbnb.de/s/x", "modus": "allein"}, headers=ich).json() == {"allein": ["airbnb.de"]}
    assert web.get("/erweiterung", headers=ich).json()["allein"] == ["airbnb.de"] and web.get("/erweiterung", headers=kollege).json()["allein"] == []
    assert web.put("/erweiterung/websites", json={"bereich": "airbnb.de", "modus": "immer"}, headers=ich).status_code == 422
    assert web.put("/erweiterung/websites", json={"bereich": "10.0.0.1", "modus": "allein"}, headers=ich).status_code == 422
    assert web.put("/erweiterung/websites", json={"bereich": "airbnb.de", "modus": "fragen"}, headers=ich).json() == {"allein": []}


async def test_seitenleiste_gibt_aufgabe_antwort_und_stopp(personen, monkeypatch):
    chef, gesendet, rufe = personen["nord_inhaber"], [], []

    async def sende(meldung):
        gesendet.append(meldung)

    monkeypatch.setattr(wege.aufgaben, "starte", lambda konto, text, adresse=None: rufe.append(("starte", text, adresse)) or ("laeuft" if "zwei" in text else ""))
    monkeypatch.setattr(wege.aufgaben, "antworte", lambda konto, wert, nummer="": rufe.append(("antworte", wert, nummer)) or wert == "ja")
    monkeypatch.setattr(wege.aufgaben, "stoppe", lambda konto: rufe.append(("stoppe",)) or True)
    await wege.von_der_leiste(chef, {"art": "aufgabe", "text": "  Such   auf Airbnb ", "adresse": "airbnb.de"}, sende)
    await wege.von_der_leiste(chef, {"art": "aufgabe", "text": "Aufgabe zwei"}, sende)
    await wege.von_der_leiste(chef, {"art": "aufgabe", "text": "x"}, sende)
    await wege.von_der_leiste(chef, {"art": "aufgabe", "text": "Such", "adresse": "javascript:alert(1)"}, sende)
    await wege.von_der_leiste(chef, {"art": "antwort", "wert": "ja", "id": "abc"}, sende)
    await wege.von_der_leiste(chef, {"art": "antwort", "wert": "vielleicht"}, sende)
    await wege.von_der_leiste(chef, {"art": "stopp"}, sende)
    await wege.von_der_leiste(chef, {"art": "stand?"}, sende)
    await wege.von_der_leiste(chef, {"art": "unbekannt"}, sende)
    assert rufe == [("starte", "Such auf Airbnb", "https://airbnb.de/"), ("starte", "Aufgabe zwei", None), ("antworte", "ja", "abc"), ("antworte", "vielleicht", ""), ("stoppe",)]
    assert [m["art"] for m in gesendet] == ["hinweis", "hinweis", "hinweis", "hinweis", "stand"] and "läuft schon" in gesendet[0]["text"]
    assert "genauer" in gesendet[1]["text"] and "nicht öffnen" in gesendet[2]["text"] and gesendet[4] == {"art": "stand", "aufgabe": None}


def test_belege_auflisten_holen_und_loeschen(personen):
    from server.erweiterung import dateien

    chef = personen["nord_inhaber"]
    nummer = dateien.speichere(chef, "Booking Aurich", "application/pdf", b"%PDF beleg", "https://secure.booking.com/x")
    client = TestClient(app)
    ich, fremd = kopf(client, "inhaber@nord.test"), kopf(client, "mitarbeiter@nord.test")
    liste = client.get("/erweiterung/dateien", headers=ich).json()
    assert [(b["name"], b["groesse"]) for b in liste] == [("Booking Aurich.pdf", 10)] and "inhalt" not in liste[0]
    antwort = client.get(f"/erweiterung/dateien/{nummer}", headers=ich)
    assert antwort.content == b"%PDF beleg" and antwort.headers["content-type"] == "application/pdf" and "Booking%20Aurich.pdf" in antwort.headers["content-disposition"]
    assert client.get(f"/erweiterung/dateien/{nummer}", headers=fremd).status_code == 404 and client.get("/erweiterung/dateien", headers=fremd).json() == []
    assert client.delete(f"/erweiterung/dateien/{nummer}", headers=fremd).status_code == 404
    assert client.delete(f"/erweiterung/dateien/{nummer}", headers=ich).json() == {"status": "geloescht"} and client.get("/erweiterung/dateien", headers=ich).json() == []
