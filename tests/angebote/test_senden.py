import asyncio

import pytest

from server.anbieter import tuer as anbieter
from server.anbindungen import tuer as anbindungen
from server.agenten import ablage as agenten
from server.angebote import abholen, ablage, entwerfen, senden, zuordnen
from server.kern import protokoll
from tests.angebote.listen import posten


@pytest.fixture
def entwurf(personen, monkeypatch):
    chef = personen["nord_inhaber"]
    monkeypatch.setattr(senden, "PAUSE_SEKUNDEN", 0)
    ablage.ersetze_haendler(chef, [{"schluessel": "h/1", "name": "Opel Zentrum", "marken": ["Opel"], "max_km": None, "max_jahre": None,
                                    "emails": ["o@zentrum.test"], "felder": {}}])
    ablage.setze_einstellungen(chef, crm_bcc="7986410@bcc.hubspot.com")
    nummer = abholen.nimm_auf(chef, "KW46 Corsa.xlsx", posten(), "hochgeladen")
    asyncio.run(entwerfen.erstelle(chef))
    return chef, nummer


@pytest.fixture
def gmail(monkeypatch):
    gesendet = []
    monkeypatch.setattr(anbindungen, "gmail_zugang", lambda konto, fach="": ("omar@2trde.test", "app-passwort"))

    def sende(adresse, passwort, nachricht, bcc=None):
        gesendet.append((nachricht, bcc))
        return f"<{len(gesendet)}@2trde.test>"

    monkeypatch.setattr(anbieter.gmail, "sende", sende)
    return gesendet


def test_aendern_und_verwerfen(entwurf):
    chef, nummer = entwurf
    mail = senden.liste(chef)[0]
    with pytest.raises(ValueError):
        senden.aendere(chef, mail["id"], " ", "x")
    assert senden.aendere(chef, mail["id"], "Neuer Betreff", "Neuer Text")
    assert senden.liste(chef)[0]["betreff"] == "Neuer Betreff"
    assert senden.verwirf(chef, mail["id"]) and senden.liste(chef) == [] and not senden.verwirf(chef, mail["id"])
    assert zuordnen.passende(chef, nummer)[0]["status"] == "verworfen"
    assert asyncio.run(entwerfen.erstelle(chef))["status"] == "nichts_neu"              # Verworfenes kommt nicht wieder


def test_ohne_ja_ohne_gmail_und_mit_test_zugang_geht_nichts(entwurf, monkeypatch):
    chef, _ = entwurf
    mail = senden.liste(chef)[0]
    with pytest.raises(senden.NichtErlaubt, match="Gmail"):
        senden.freigeben(chef, [mail["id"]])
    monkeypatch.setattr(anbindungen, "gmail_zugang", lambda konto, fach="": ("omar@2trde.test", "pw"))
    with pytest.raises(senden.NichtErlaubt, match="Test-Zugang"):
        senden.freigeben({**chef, "demo_konto": True}, [mail["id"]])
    assert asyncio.run(senden.sende_freigegebene(chef)) == {"status": "fertig", "gesendet": 0, "fehler": 0, "zurueck": 0}   # nichts freigegeben


def test_freigeben_und_senden_mit_anhang_und_bcc(entwurf, gmail):
    chef, nummer = entwurf
    mail = senden.liste(chef)[0]
    assert senden.freigeben(chef, [mail["id"]]) == 1 and senden.freigeben(chef, [mail["id"]]) == 0
    assert asyncio.run(senden.sende_freigegebene(chef)) == {"status": "fertig", "gesendet": 1, "fehler": 0, "zurueck": 0}
    nachricht, bcc = gmail[0]
    assert nachricht["To"] == "o@zentrum.test" and "omar@2trde.test" in nachricht["From"] and bcc == ["7986410@bcc.hubspot.com"]
    assert [t.get_filename() for t in nachricht.walk() if t.get_filename()] == ["KW46 Corsa.xlsx"]
    assert senden.zahl(chef)["gesendet"] == 1 and senden.liste(chef) == []
    assert zuordnen.passende(chef, nummer)[0]["status"] == "gesendet"
    assert asyncio.run(senden.sende_freigegebene(chef))["gesendet"] == 0                      # nie zweimal
    laeufe = agenten.laeufe(chef)
    assert [(l["agent"], l["aufgabe"], l["ergebnis"]) for l in laeufe if l["agent"] == "post"] == [("post", "Mails an Händler senden", "1 gesendet.")]
    assert any(l["agent"] == "schreib" and l["ergebnis"].startswith("1 Entwürfe") for l in laeufe)
    eintraege = [e for e in protokoll.lies(chef) if e["aktion"] == "mail_gesendet"]
    assert len(eintraege) == 1 and "Opel" not in str(eintraege[0]["einzelheiten"])          # der Text steht nicht im Protokoll


def test_fehler_beim_senden_bleibt_sichtbar(entwurf, gmail, monkeypatch):
    chef, _ = entwurf

    def kaputt(*args, **kwargs):
        raise anbieter.AnbieterFehler("Gmail: Senden hat nicht geklappt")

    monkeypatch.setattr(anbieter.gmail, "sende", kaputt)
    senden.freigeben(chef, [senden.liste(chef)[0]["id"]])
    assert asyncio.run(senden.sende_freigegebene(chef))["fehler"] == 1
    mail = senden.liste(chef)[0]
    assert (mail["status"], mail["fehler"]) == ("fehler", "Gmail: Senden hat nicht geklappt")


def test_aendern_und_verwerfen_von_hand_werden_korrekturen(entwurf, monkeypatch):
    from server.gedaechtnis import tuer as gedaechtnis

    chef, _ = entwurf
    gemerkt = []
    def merke(konto, bereich, was, vorher="", nachher="", worum=""):
        gemerkt.append((bereich, was, vorher, nachher, worum))

    monkeypatch.setattr(gedaechtnis, "merke_korrektur", merke)
    mail = senden.liste(chef)[0]
    assert senden.aendere(chef, mail["id"], mail["betreff"], mail["text"])                 # ohne korrektur: nichts gemerkt
    assert senden.aendere(chef, mail["id"], mail["betreff"], mail["text"], korrektur="von_hand")   # gleicher Text: nichts
    assert gemerkt == []
    assert senden.aendere(chef, mail["id"], "Neu", "Sehr geehrter Herr König,", korrektur="kürzer und per Sie")
    assert gemerkt[0][:2] == ("haendler_mail", "wunsch") and gemerkt[0][3].endswith("Sehr geehrter Herr König,")
    assert "Wunsch: kürzer und per Sie" in gemerkt[0][4]
    assert senden.verwirf(chef, mail["id"], von_hand=True)
    assert gemerkt[1][:2] == ("haendler_mail", "verworfen") and "Opel Zentrum" in gemerkt[1][4]


def test_neustart_haelt_den_versand_an(personen):
    from server.angebote import senden as s
    chef = personen["nord_inhaber"]
    with s.firmen_verbindung(chef["firma_id"]) as verbindung:
        for fehler in ("", "wird gesendet"):
            verbindung.execute("INSERT INTO angebot_mails (firma_id, konto_id, haendler_name, an, betreff, text, status, fehler, freigegeben_am) "
                               "VALUES (%s, %s, 'H', 'h@x.test', 'B', 'T', 'freigegeben', %s, now())", (chef["firma_id"], chef["id"], fehler))
    assert s.halte_alle_an() == 2
    mails = s.liste(chef)
    assert {m["status"] for m in mails} == {"entwurf"} and any("vielleicht schon gesendet" in m["fehler"] for m in mails)


async def test_stoppen_haelt_nach_der_aktuellen_mail_an(personen, monkeypatch):
    from server.agenten import tuer as agenten_tuer
    chef = personen["nord_inhaber"]
    monkeypatch.setattr(senden, "PAUSE_SEKUNDEN", 0)
    monkeypatch.setattr(anbindungen, "gmail_zugang", lambda konto, fach="": ("omar@2trde.test", "app-passwort"))
    with senden.firmen_verbindung(chef["firma_id"]) as verbindung:
        for nr in range(4):
            verbindung.execute("INSERT INTO angebot_mails (firma_id, konto_id, haendler_name, an, betreff, text, status, freigegeben_am) "
                               "VALUES (%s, %s, %s, 'h@x.test', 'B', 'T', 'freigegeben', now())", (chef["firma_id"], chef["id"], f"H{nr}"))
    gesendet = []

    def sende(adresse, passwort, nachricht, bcc=None):
        gesendet.append(nachricht["To"])
        if len(gesendet) == 2:                                                   # mitten im Versand drückt jemand „Stoppen“
            assert agenten_tuer.stoppe_alle(personen["nord_mitarbeiter"]) == 0     # fremde Läufe nie
            assert agenten_tuer.stoppe_alle(chef) == 1
        return f"<{len(gesendet)}@x>"

    monkeypatch.setattr(anbieter.gmail, "sende", sende)
    ergebnis = await senden.sende_freigegebene(chef)
    assert ergebnis == {"status": "gestoppt", "gesendet": 2, "fehler": 0, "zurueck": 2} and len(gesendet) == 2
    assert senden.zahl(chef)["entwuerfe"] == 2 and senden.zahl(chef)["wird_gesendet"] == 0
    lauf = [l for l in agenten.laeufe(chef) if l["agent"] == "post"][0]
    assert lauf["status"] == "gestoppt" and lauf["ergebnis"] == "Gestoppt. 2 gesendet, 2 zurück auf Entwurf."
