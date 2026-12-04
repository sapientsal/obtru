"""Der Sprach-Dienst über seine Adressen, mit nachgebauten Anbietern."""

import pytest
from fastapi.testclient import TestClient

from server.anbieter import tuer as anbieter
from server.anbieter.tuer import ENDE
from server.app import app
from server.kern import firmen, konten, verbrauch
from tests.sprache.hilfe import FalscherDenker, FalscherSprecher, FalscherZuhoerer


@pytest.fixture
def web(personen):
    return TestClient(app)


def anmelden(web, email="inhaber@nord.test"):
    antwort = web.post("/anmelden", json={"email": email, "passwort": "ein-langes-passwort"})
    return antwort.json()["schluessel"]


def kopf(web, email="inhaber@nord.test"):
    return {"Authorization": f"Bearer {anmelden(web, email)}"}


def warte_bis(bedingung, sekunden=3.0):
    """Das Gesprächsende wird auf dem Server nach dem Trennen abgearbeitet."""
    import time

    ende = time.monotonic() + sekunden
    while not bedingung() and time.monotonic() < ende:
        time.sleep(0.02)


@pytest.fixture
def falsche_anbieter(monkeypatch):
    teile = {"zuhoerer": FalscherZuhoerer(), "denker": FalscherDenker(), "sprecher": FalscherSprecher()}

    async def baue_sprecher(stimme, modell, laufend):
        teile["wahl"] = (stimme, modell, laufend)
        return teile["sprecher"]

    def baue_zuhoerer(voreilig, schwelle_ende, schwelle_frueh, schluesselwoerter=None):
        teile["schwellen"] = (schwelle_ende, schwelle_frueh)
        return teile["zuhoerer"]

    monkeypatch.setattr(anbieter, "baue_zuhoerer", baue_zuhoerer)
    monkeypatch.setattr(anbieter, "baue_denker", lambda name: teile["denker"])

    async def arbeite(auftrag, daten, form):          # der Arbeitskopf lernt in diesen Tests nichts
        return form(aenderungen=[]), {"modell": "claude-sonnet-5-5", "eingabe": 1, "ausgabe": 1}

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    monkeypatch.setattr(anbieter, "baue_sprecher", baue_sprecher)
    return teile


def test_wahl_wird_gemerkt(web):
    ich = kopf(web)
    assert web.get("/sprache/wahl", headers=ich).json() == {}
    gespeichert = web.put("/sprache/wahl", json={"stimme": "s1", "fremd": 1}, headers=ich).json()
    assert gespeichert == {"stimme": "s1"}
    assert web.get("/sprache/wahl", headers=ich).json() == {"stimme": "s1"}
    assert web.get("/sprache/wahl").status_code == 401


def test_anbieter_uebersicht_braucht_anmeldung_und_zeigt_keine_schluessel(web, monkeypatch):
    monkeypatch.setenv("DEEPGRAM_API_KEY", "sehr-geheim")
    assert web.get("/sprache/anbieter").status_code == 401
    antwort = web.get("/sprache/anbieter", headers=kopf(web))
    assert antwort.json()["zuhoeren"]["bereit"] is True
    assert "sehr-geheim" not in antwort.text


def test_gespraech_ohne_anmeldung_wird_abgewiesen(web, falsche_anbieter):
    with web.websocket_connect("/sprache/gespraech") as leitung:
        leitung.send_json({"schluessel": "erfunden"})
        assert leitung.receive_json() == {"art": "fehler", "text": "Nicht angemeldet"}


def test_ganzes_gespraech_mit_protokoll_und_verbrauch(web, falsche_anbieter, monkeypatch):
    schluessel = anmelden(web)
    from server.gedaechtnis import ablage
    from server.gedaechtnis import tuer as gedaechtnis

    from server.aufgaben import tuer as aufgaben

    gelernt, gesucht = [], []
    monkeypatch.setattr(gedaechtnis, "starte_lernen", lambda konto, gespraech, herkunft=None: gelernt.append((gespraech, herkunft)))
    monkeypatch.setattr(aufgaben, "starte_erkennen", lambda konto, gespraech: gesucht.append(gespraech))
    ablage.lege_an(konten.finde_fuer_anmeldung("inhaber@nord.test"), "ich", "person", "Du wartest auf WOBCOM.", "gesagt")
    with web.websocket_connect("/sprache/gespraech") as leitung:
        leitung.send_json({"schluessel": schluessel, "kopf": "claude", "stimme": "s1", "voreilig": False,
                           "laufend": False, "schwelle_ende": 0.6, "schwelle_frueh": 0.35})
        assert leitung.receive_json()["art"] == "bereit"
        leitung.send_bytes(b"\x00\x10" * 160)
        falsche_anbieter["zuhoerer"].sag(ENDE, "Worauf warte ich?")
        meldungen, ton = [], []
        while not meldungen or meldungen[-1]["art"] != "antwort_fertig":
            nachricht = leitung.receive()
            if nachricht.get("bytes"):
                ton.append(nachricht["bytes"])
            else:
                meldungen.append(__import__("json").loads(nachricht["text"]))
    assert ton == ["<Guten Morgen.>".encode(), "<Heute ist viel los.>".encode()]
    assert meldungen[-1]["antwort"] == "Guten Morgen. Heute ist viel los."
    assert falsche_anbieter["wahl"] == ("s1", None, False)
    assert falsche_anbieter["schwellen"] == (0.6, 0.35)
    assert falsche_anbieter["zuhoerer"].ton == [b"\x00\x10" * 160]
    anweisung = falsche_anbieter["denker"].aufrufe[0][0]
    assert "- Du wartest auf WOBCOM." in anweisung and "Assistent von inhaber nord" in anweisung
    # Nach dem Gespräch bekommt das Gedächtnis die Mitschrift zum Lernen.
    warte_bis(lambda: gelernt)
    assert gelernt == [([{"role": "user", "content": "Worauf warte ich?"},
                         {"role": "assistant", "content": "Guten Morgen. Heute ist viel los."}], None)]
    warte_bis(lambda: gesucht)
    assert gesucht == [gelernt[0][0]]              # dasselbe Gespräch geht auch an die Aufgaben-Suche

    eintraege = web.get("/protokoll", headers={"Authorization": f"Bearer {schluessel}"}).json()
    eintrag = next(e for e in eintraege if e["aktion"] == "antwort")
    assert (eintrag["modul"], eintrag["aktion"]) == ("sprache", "antwort")
    assert eintrag["einzelheiten"]["frage"] == "Worauf warte ich?"
    assert eintrag["einzelheiten"]["voreilig"] is False
    assert eintrag["einzelheiten"]["schwelle_ende"] == 0.6 and eintrag["einzelheiten"]["laufend"] is False
    firma = konten.finde_fuer_anmeldung("inhaber@nord.test")["firma_id"]
    stand = verbrauch.stand(firma)
    assert stand["ki_aufrufe"]["wert"] == 1
    # Denken: 1000 x 0,10 + 40 x 0,50 = 120. Sprechen: 32 Zeichen zu 0,04 $ je 1000 = 1280.
    assert eintrag["einzelheiten"]["kosten"] == {
        "denken": 120, "sprechen": 1280, "verworfen": 0, "summe": 1400, "ohne_preis": []}
    assert eintrag["kosten_mikro"] == 1400
    assert meldungen[-1]["kosten"]["summe"] == 1400
    gespraech = [e for e in web.get("/protokoll", headers={"Authorization": f"Bearer {anmelden(web)}"}).json()
                 if e["aktion"] == "gespraech"]
    assert len(gespraech) == 1 and "minuten" in gespraech[0]["einzelheiten"]
    assert stand["kosten_cent"]["wert"] >= 0.14


def test_aufgebrauchte_sprechzeit_sperrt_das_gespraech(web, falsche_anbieter, db):
    firma = firmen.lege_firma_an("Kleine Firma", grenze_sprachminuten=1)
    konten.lege_konto_an(firma, "a@klein.test", "A", "inhaber", "ein-langes-passwort")
    verbrauch.buche(firma, sprachminuten=1)
    with web.websocket_connect("/sprache/gespraech") as leitung:
        leitung.send_json({"schluessel": anmelden(web, "a@klein.test")})
        assert "aufgebraucht" in leitung.receive_json()["text"]


def test_fehlender_anbieter_wird_gemeldet(web, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with web.websocket_connect("/sprache/gespraech") as leitung:
        leitung.send_json({"schluessel": anmelden(web)})
        assert "ANTHROPIC_API_KEY fehlt" in leitung.receive_json()["text"]


def test_stimmen_bibliothek_und_uebernehmen_nur_in_der_test_umgebung(web, monkeypatch):
    async def bibliothek(sprache, suche, seite):
        return {"mehr": False, "stimmen": [{"id": "b1", "name": f"{sprache}:{suche}:{seite}"}]}

    async def uebernehmen(besitzer, stimme, name):
        return "neu1"

    monkeypatch.setattr(anbieter, "stimmen_bibliothek", bibliothek)
    monkeypatch.setattr(anbieter, "stimme_uebernehmen", uebernehmen)
    ich = kopf(web)
    liste = web.get("/sprache/stimmen/bibliothek?suche=ruhig&seite=1", headers=ich).json()
    assert liste["stimmen"][0]["name"] == "de:ruhig:1"
    eingabe = {"besitzer": "p1", "id": "b1", "name": "Lena"}
    monkeypatch.delenv("DEMO_ANMELDUNG", raising=False)
    assert web.post("/sprache/stimmen/uebernehmen", json=eingabe, headers=ich).status_code == 403
    monkeypatch.setenv("DEMO_ANMELDUNG", "1")
    assert web.post("/sprache/stimmen/uebernehmen", json=eingabe, headers=ich).json() == {"id": "neu1"}
    assert web.get("/protokoll", headers=ich).json()[0]["aktion"] == "stimme_uebernommen"


def test_kennenlernen_obtru_spricht_zuerst_und_lernt_danach(web, falsche_anbieter, monkeypatch):
    from server.gedaechtnis import tuer as gedaechtnis

    gelernt = []
    monkeypatch.setattr(gedaechtnis, "starte_lernen", lambda konto, gespraech, herkunft=None: gelernt.append((gespraech, herkunft)))
    with web.websocket_connect("/sprache/gespraech") as leitung:
        leitung.send_json({"schluessel": anmelden(web), "modus": "kennenlernen", "voreilig": False})
        meldungen = []
        while not meldungen or meldungen[-1]["art"] != "antwort_fertig":
            nachricht = leitung.receive()
            if nachricht.get("text"):
                meldungen.append(__import__("json").loads(nachricht["text"]))
    assert meldungen[0]["art"] == "bereit" and meldungen[-1]["eroeffnung"] is True and meldungen[-1]["frage"] == ""
    anweisung, verlauf = falsche_anbieter["denker"].aufrufe[0]
    assert "Kennenlern-Gespräch" in anweisung and "- Wer du bist und was deine Firma macht" in anweisung
    assert verlauf[-1]["content"] == gedaechtnis.EROEFFNUNG
    # Die Eröffnung selbst ist keine Aussage des Menschen und wird nicht als solche gelernt.
    warte_bis(lambda: gelernt)
    assert gelernt == [([{"role": "assistant", "content": "Guten Morgen. Heute ist viel los."}], "kennenlernen")]


def test_nacherzaehlen_geht_nur_in_die_meeting_sortierung(web, falsche_anbieter, monkeypatch):
    from server.aufgaben import tuer as aufgaben
    from server.gedaechtnis import tuer as gedaechtnis
    from server.meetings import tuer as meetings

    erzaehlt, anderes = [], []
    monkeypatch.setattr(meetings, "starte_nacherzaehltes", lambda konto, gespraech: erzaehlt.append(gespraech))
    monkeypatch.setattr(gedaechtnis, "starte_lernen", lambda *a, **k: anderes.append("lernen"))
    monkeypatch.setattr(aufgaben, "starte_erkennen", lambda *a, **k: anderes.append("erkennen"))
    with web.websocket_connect("/sprache/gespraech") as leitung:
        leitung.send_json({"schluessel": anmelden(web), "modus": "nacherzaehlen", "voreilig": False})
        meldungen = []
        while not meldungen or meldungen[-1]["art"] != "antwort_fertig":
            nachricht = leitung.receive()
            if nachricht.get("text"):
                meldungen.append(__import__("json").loads(nachricht["text"]))
    anweisung, verlauf = falsche_anbieter["denker"].aufrufe[0]
    assert "Meeting nacherzählen" in anweisung and verlauf[-1]["content"] == meetings.NACHERZAEHL_EROEFFNUNG
    warte_bis(lambda: erzaehlt)
    assert len(erzaehlt) == 1 and anderes == []


def test_schnellfrage_zaehlt_wie_eine_gesprochene_frage(web, falsche_anbieter):
    with web.websocket_connect("/sprache/gespraech") as leitung:
        leitung.send_json({"schluessel": anmelden(web), "frage": "  Was steht bei   mir an? ", "voreilig": False})
        meldungen = []
        while not meldungen or meldungen[-1]["art"] != "antwort_fertig":
            nachricht = leitung.receive()
            if nachricht.get("text"):
                meldungen.append(__import__("json").loads(nachricht["text"]))
    assert {"art": "gehoert", "text": "Was steht bei mir an?"} in meldungen
    assert meldungen[-1]["frage"] == "Was steht bei mir an?" and meldungen[-1]["eroeffnung"] is False
    assert falsche_anbieter["denker"].aufrufe[0][1][-1] == {"role": "user", "content": "Was steht bei mir an?"}
    assert web.get("/ich", headers=kopf(web)).json()["demo"] in (True, False)


def test_alter_freitext_laesst_sich_uebernehmen(web, monkeypatch):
    from server.sprache import lage, wissen

    ich = kopf(web)
    assert web.post("/sprache/lage/uebernehmen", headers=ich).json() == {"uebernommen": False}
    monkeypatch.setattr(wissen, "uebernimm_lage", lambda konto: True)
    assert web.post("/sprache/lage/uebernehmen", headers=ich).json() == {"uebernommen": True}
    assert lage.lies(konten.finde_fuer_anmeldung("inhaber@nord.test")) == ""


def test_getippt_aus_einer_textnachricht():
    from server.sprache.wege import getippt_aus

    assert getippt_aus('{"art": "getippt", "text": "Hol die Listen"}') == "Hol die Listen"
    assert getippt_aus('{"art": "anderes", "text": "x"}') == "" and getippt_aus("kein json") == "" and getippt_aus("[1]") == ""


def test_aussprache_ansehen_und_vergessen(personen):
    from fastapi.testclient import TestClient

    from server.app import app
    from server.sprache import aussprache

    web = TestClient(app)
    ich = {"Authorization": f"Bearer {web.post('/anmelden', json={'email': 'inhaber@nord.test', 'passwort': 'ein-langes-passwort'}).json()['schluessel']}"}
    aussprache.merke(personen["nord_inhaber"], "BYD", "Bi Wai Di", "ki", "BYD")
    assert [(e["wort"], e["gesagt"]) for e in web.get("/sprache/aussprache", headers=ich).json()] == [("BYD", "Bi Wai Di")]
    assert web.delete("/sprache/aussprache/BYD", headers=ich).json() == {"status": "vergessen"}
    assert web.delete("/sprache/aussprache/BYD", headers=ich).status_code == 404


def test_hoertest_ueber_die_adresse(personen, monkeypatch):
    from fastapi.testclient import TestClient

    from server.app import app
    from server.sprache import hoertest

    async def pruefe(konto, saetze=None, modell=None):
        return {"modell": modell or "standard", "mittel": 88, "saetze": []}

    monkeypatch.setattr(hoertest, "pruefe", pruefe)
    web = TestClient(app)
    ich = {"Authorization": f"Bearer {web.post('/anmelden', json={'email': 'inhaber@nord.test', 'passwort': 'ein-langes-passwort'}).json()['schluessel']}"}
    assert web.post("/sprache/hoertest", json={"modell": "eleven_v4_turbo"}, headers=ich).json()["mittel"] == 88
    assert web.post("/sprache/hoertest", json={}).status_code == 401
