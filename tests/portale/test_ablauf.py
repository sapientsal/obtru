import asyncio

import pytest

from server.anbieter import tuer as anbieter
from server.anbindungen import verbindung
from server.kern import protokoll, tresor
from server.portale import ablage, ablauf
from server.portale.browser import PortalFehler
from tests.portale.hilfe import kopf

CRM = ablauf.PORTALE["crm"]


@pytest.fixture
def bereit(monkeypatch):
    monkeypatch.setenv("OBTRU_TRESOR_SCHLUESSEL", tresor.neuer_schluessel())
    monkeypatch.setattr(ablauf, "pruefe_adresse", lambda adresse: adresse)          # das Testportal läuft ohne https


def test_adresse_der_login_seite():
    assert ablauf.pruefe_adresse(" https://crm.unfoldsales.de/login ") == "https://crm.unfoldsales.de/login"
    for falsch in ("crm.unfoldsales.de", "http://crm.unfoldsales.de", "https://localhost/", ""):
        with pytest.raises(ValueError, match="https://"):
            ablauf.pruefe_adresse(falsch)


async def warte(konto, nummer):
    for _ in range(200):
        anfrage = next(a for a in await asyncio.to_thread(ablage.anfragen, konto) if a["id"] == nummer)
        if anfrage["status"] != "laeuft":
            return anfrage
        await asyncio.sleep(0.1)
    raise AssertionError("Die Frage wurde nicht fertig")


async def test_verbinden_fragen_abmelden(personen, portal, bereit, monkeypatch):
    chef = personen["nord_inhaber"]
    monkeypatch.setattr(anbieter, "arbeite", kopf([]))
    with pytest.raises(PortalFehler):
        await ablauf.verbinde(chef, CRM, f"{portal.adresse}/login", "salem@unfold.test", "falsch")
    assert ablauf.fehlbild(chef, CRM)[:2] == b"\xff\xd8" and ablauf.fehlbild(personen["nord_mitarbeiter"], CRM) is None
    assert await asyncio.to_thread(ablauf.verbunden, chef) == []
    with pytest.raises(ValueError, match="fehlen"):
        await ablauf.verbinde(chef, CRM, f"{portal.adresse}/login", " ", "x")
    await ablauf.verbinde(chef, CRM, f"{portal.adresse}/login", " salem@unfold.test ", "richtig")
    assert await asyncio.to_thread(ablauf.verbunden, chef) == [CRM]
    gespeichert = await asyncio.to_thread(verbindung.marken, chef, CRM.adapter)
    assert gespeichert["adresse"] == f"{portal.adresse}/start" and "richtig" not in str(gespeichert)
    assert gespeichert["bereiche"] == ["localhost"] and ablauf.fehlbild(chef, CRM) is None

    fertig = []
    nummer = ablauf.frage(chef, CRM, "Wie viele Verträge gestern?", fertig.append)
    anfrage = await warte(chef, nummer)
    await asyncio.sleep(0.05)
    assert (anfrage["status"], anfrage["antwort"], anfrage["quelle"]) == ("fertig", "Gestern wurden 12 Verträge gemacht.", f"{portal.adresse}/statistik")
    assert [a["id"] for a in fertig] == [nummer] and ablauf.bild(nummer)[:2] == b"\xff\xd8"
    assert [k["adresse"] for k in await asyncio.to_thread(ablage.karte, chef, "crm")][0].endswith("/statistik")
    eintraege = await asyncio.to_thread(protokoll.lies, chef)
    assert any(e["aktion"] == "gelesen" for e in eintraege) and "richtig" not in str(eintraege)

    portal.version = 2                                                                 # das CRM bekommt ein Update
    anfrage = await warte(chef, ablauf.frage(chef, CRM, "Verträge gestern?"))
    assert anfrage["antwort"].startswith("Gestern wurden 12") and "hat sich verändert" in anfrage["antwort"]

    with pytest.raises(LookupError):
        ablauf.frage(personen["nord_mitarbeiter"], CRM, "x")
    assert ablauf.melde_ab(chef, CRM) and not ablauf.melde_ab(chef, CRM)
    assert await asyncio.to_thread(ablage.karte, chef, "crm") == [] and await asyncio.to_thread(ablauf.verbunden, chef) == []


async def test_abgelaufene_anmeldung_wird_gemeldet(personen, portal, bereit, monkeypatch):
    chef = personen["nord_inhaber"]
    monkeypatch.setattr(anbieter, "arbeite", kopf([]))
    await asyncio.to_thread(verbindung.speichere, chef, CRM.adapter, "CRM", "salem@unfold.test",
                            {"anmelde_adresse": f"{portal.adresse}/login", "adresse": f"{portal.adresse}/start", "zustand": None})
    anfrage = await warte(chef, ablauf.frage(chef, CRM, "Verträge?"))
    assert anfrage["status"] == "fehler" and "neu sehen" in anfrage["fehler"]
    assert (await asyncio.to_thread(verbindung.stand, chef))[CRM.adapter]["status"] == "fehler"


async def test_mit_name_und_pin(personen, portal, bereit, monkeypatch):
    chef = personen["nord_inhaber"]
    portal.pin_art = "knoepfe"
    monkeypatch.setattr(anbieter, "arbeite", kopf([]))
    with pytest.raises(ValueError, match="Name und PIN"):
        await ablauf.verbinde(chef, CRM, f"{portal.adresse}/login", "Salem Rmeihi", "", art="name_pin")
    with pytest.raises(ValueError, match="Art der Anmeldung"):
        await ablauf.verbinde(chef, CRM, f"{portal.adresse}/login", "Salem Rmeihi", "4711", art="fingerabdruck")
    await ablauf.verbinde(chef, CRM, f"{portal.adresse}/login", "Salem Rmeihi", "4711", art="name_pin")
    gespeichert = await asyncio.to_thread(verbindung.marken, chef, CRM.adapter)
    assert gespeichert["art"] == "name_pin" and "4711" not in str(gespeichert)
    anfrage = await warte(chef, ablauf.frage(chef, CRM, "Wie viele Verträge gestern?"))
    assert anfrage["antwort"] == "Gestern wurden 12 Verträge gemacht."
    await asyncio.to_thread(verbindung.setze_marken, chef, CRM.adapter, {**gespeichert, "zustand": None})   # das CRM hat abgemeldet
    anfrage = await warte(chef, ablauf.frage(chef, CRM, "Und heute?"))
    assert anfrage["status"] == "fehler" and "neu sehen" in anfrage["fehler"]


async def test_erst_aus_dem_stand_dann_live(personen, portal, bereit, monkeypatch):
    from server.portale.stand import AusDemStand

    chef = personen["nord_inhaber"]
    zustand = {"cookies": [{"name": "sitzung", "value": "ok", "domain": "localhost", "path": "/"}], "origins": []}
    await asyncio.to_thread(verbindung.speichere, chef, CRM.adapter, "CRM", "s@u.test",
                            {"anmelde_adresse": f"{portal.adresse}/login", "adresse": f"{portal.adresse}/start", "zustand": zustand})
    await asyncio.to_thread(ablage.speichere_stand, chef, "crm", f"{portal.adresse}/statistik", "Statistik", "Verträge gestern: 12")
    live_kopf = kopf([])
    gefragt = []

    async def arbeite(auftrag, daten, form, beilagen=None):
        gefragt.append(form.__name__)
        if form is AusDemStand:
            gefunden = "gestern" in daten["frage"]
            return AusDemStand(gefunden=gefunden, antwort="Gestern 12 Verträge." if gefunden else "", quelle=f"{portal.adresse}/statistik"), {
                "modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 900, "ausgabe": 20, "cache_gelesen": 0}
        return await live_kopf(auftrag, daten, form, beilagen)

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    besucht = len(portal.besucht)
    anfrage = await warte(chef, ablauf.frage(chef, CRM, "Wie viele Verträge gestern?"))
    assert anfrage["antwort"].startswith("Gestern 12 Verträge. (Stand ") and gefragt == ["AusDemStand"] and len(portal.besucht) == besucht
    anfrage = await warte(chef, ablauf.frage(chef, CRM, "Und heute?"))                 # steht nicht im Stand: live nachschauen
    assert gefragt[1:] == ["AusDemStand", "Schritt", "Schritt"] and anfrage["quelle"].endswith("/statistik")


async def test_nach_dem_verbinden_lernt_obtru_das_portal_kennen(personen, portal, bereit, monkeypatch):
    from server.portale import abholen
    from server.portale.erkunden import Erkundet, Seitenbild

    chef = personen["nord_inhaber"]

    async def arbeite(auftrag, daten, form, beilagen=None):
        return Erkundet(seiten=[Seitenbild(nr=s["nr"], inhalt=f"Seite {s['titel']}", wichtig="Freie Gebiete" in s["auszug"] or s["titel"] == "Statistik")
                                for s in daten["seiten"]]), {"modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 5000, "ausgabe": 300,
                                                             "cache_gelesen": 0}

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    monkeypatch.setattr(abholen, "PAUSE_SEKUNDEN", 0)
    with pytest.raises(LookupError):
        ablauf.frage(chef, CRM, "x")
    await ablauf.verbinde(chef, CRM, f"{portal.adresse}/login", "salem@unfold.test", "richtig")
    assert ablauf.starte_erkunden(chef, CRM) and not ablauf.starte_erkunden(chef, CRM)          # läuft schon
    for _ in range(300):
        if ablauf.erkundung(chef, CRM)["zustand"] != "laeuft":
            break
        await asyncio.sleep(0.1)
    stand_ = ablauf.erkundung(chef, CRM)
    assert stand_["zustand"] == "fertig" and "wichtig: " in stand_["schritt"] and "Statistik" in stand_["schritt"]
    wichtige = await asyncio.to_thread(ablage.karte, chef, "crm", True)
    assert sorted(w["adresse"].replace(portal.adresse, "") for w in wichtige) == ["/start#obtru:Gebiete", "/statistik"]
    portal.besucht.clear()
    await abholen.hole_ab(chef)
    staende = await asyncio.to_thread(ablage.staende, chef, "crm")
    assert any("Freie Gebiete: 7" in s["text"] for s in staende) and "/kunden" not in portal.besucht
    assert any(e["aktion"] == "erkundet" for e in await asyncio.to_thread(protokoll.lies, chef))


async def test_kennenlernen_mit_abgelaufener_anmeldung(personen, portal, bereit):
    chef = personen["nord_inhaber"]
    await asyncio.to_thread(verbindung.speichere, chef, CRM.adapter, "CRM", "s@u.test",
                            {"anmelde_adresse": f"{portal.adresse}/login", "adresse": f"{portal.adresse}/start", "zustand": None})
    ablauf.starte_erkunden(chef, CRM)
    for _ in range(200):
        if ablauf.erkundung(chef, CRM)["zustand"] != "laeuft":
            break
        await asyncio.sleep(0.1)
    assert ablauf.erkundung(chef, CRM)["zustand"] == "fehler"
    assert (await asyncio.to_thread(verbindung.stand, chef))[CRM.adapter]["status"] == "fehler"
    assert ablauf.fehlbild(chef, CRM)[:2] == b"\xff\xd8"                  # das Bild zeigt, wo Obtru hängen blieb


def test_hubspot_beginnt_immer_auf_der_startseite():
    assert ablauf.PORTALE["hubspot"].start == "https://app.hubspot.com/" and ablauf.PORTALE["crm"].start == ""


async def test_webapp_wie_das_crm_gestern_steht_danach_im_stand(personen, portal, bereit, monkeypatch):
    from server.portale import abholen
    from server.portale.erkunden import Erkundet, Seitenbild

    chef = personen["nord_inhaber"]
    zustand = {"cookies": [{"name": "sitzung", "value": "ok", "domain": "localhost", "path": "/"}], "origins": []}
    await asyncio.to_thread(verbindung.speichere, chef, CRM.adapter, "CRM", "s@u.test",
                            {"anmelde_adresse": f"{portal.adresse}/login", "adresse": f"{portal.adresse}/app", "zustand": zustand})

    async def arbeite(auftrag, daten, form, beilagen=None):
        return Erkundet(seiten=[Seitenbild(nr=s["nr"], inhalt=s["titel"], wichtig=s["titel"].startswith(("Umsatz", "Gebiete")))
                                for s in daten["seiten"]]), {"modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 1, "ausgabe": 1,
                                                             "cache_gelesen": 0}

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    monkeypatch.setattr(abholen, "PAUSE_SEKUNDEN", 0)
    ablauf.starte_erkunden(chef, CRM)
    for _ in range(400):
        if ablauf.erkundung(chef, CRM)["zustand"] != "laeuft":
            break
        await asyncio.sleep(0.1)
    stand_ = ablauf.erkundung(chef, CRM)
    assert stand_["zustand"] == "fertig" and "Umsatz › Gestern" in stand_["gefunden"]
    await abholen.hole_ab(chef)
    staende = await asyncio.to_thread(ablage.staende, chef, "crm")
    assert any("Verträge Gestern: 15" in s["text"] for s in staende) and any("Freie Gebiete: 7" in s["text"] for s in staende)


async def test_eigene_startseite_wird_gelesen_und_ist_wichtig(personen, portal, bereit, monkeypatch):
    from server.portale.erkunden import Erkundet, Seitenbild

    chef = personen["nord_inhaber"]

    async def arbeite(auftrag, daten, form, beilagen=None):
        return Erkundet(seiten=[Seitenbild(nr=s["nr"], inhalt="x") for s in daten["seiten"]]), {
            "modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 10, "ausgabe": 10, "cache_gelesen": 0}

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    with pytest.raises(LookupError):
        ablauf.setze_startseite(chef, CRM, f"{portal.adresse}/kunden")
    await ablauf.verbinde(chef, CRM, f"{portal.adresse}/login", "salem@unfold.test", "richtig")
    with pytest.raises(ValueError, match="gehören"):
        ablauf.setze_startseite(chef, CRM, "https://example.org/fremd")
    ablauf.setze_startseite(chef, CRM, f" {portal.adresse}/kunden ")
    assert ablauf.startseite(chef, CRM) == f"{portal.adresse}/kunden"
    ablauf.starte_erkunden(chef, CRM)
    for _ in range(300):
        if ablauf.erkundung(chef, CRM)["zustand"] != "laeuft":
            break
        await asyncio.sleep(0.1)
    wichtige = await asyncio.to_thread(ablage.karte, chef, "crm", True)
    assert [w["adresse"].replace(portal.adresse, "") for w in wichtige] == ["/kunden"]


async def test_startseite_bleibt_beim_neu_anmelden(personen, portal, bereit):
    chef = personen["nord_inhaber"]
    await ablauf.verbinde(chef, CRM, f"{portal.adresse}/login", "salem@unfold.test", "richtig")
    ablauf.setze_startseite(chef, CRM, f"{portal.adresse}/konto/7/deals")
    await ablauf.verbinde(chef, CRM, f"{portal.adresse}/login", "salem@unfold.test", "richtig")
    assert ablauf.startseite(chef, CRM) == f"{portal.adresse}/konto/7/deals"


async def test_beim_kennenlernen_sagt_obtru_woran_es_hakte(personen, portal, bereit, monkeypatch):
    from server.portale import erkunden

    chef = personen["nord_inhaber"]
    await ablauf.verbinde(chef, CRM, f"{portal.adresse}/login", "salem@unfold.test", "richtig")

    async def kaputt(*args):
        raise KeyError("x")

    async def ueberlastet(*args):
        raise anbieter.AnbieterFehler("KI überlastet")

    for ersatz, erwartet in ((kaputt, "(KeyError)"), (ueberlastet, "beim Verstehen hakte es: KI überlastet")):
        monkeypatch.setattr(erkunden, "beschreibe", ersatz)
        ablauf.starte_erkunden(chef, CRM)
        for _ in range(300):
            if ablauf.erkundung(chef, CRM)["zustand"] != "laeuft":
                break
            await asyncio.sleep(0.1)
        assert erwartet in ablauf.erkundung(chef, CRM)["schritt"]
    eintrag = next(e for e in await asyncio.to_thread(protokoll.lies, chef) if e["aktion"] == "erkunden_gescheitert")
    assert eintrag["einzelheiten"]["fehler"] == "KeyError" and eintrag["einzelheiten"]["schritt"].startswith("Verstehe")
