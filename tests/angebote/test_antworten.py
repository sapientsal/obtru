import asyncio
from datetime import datetime, timedelta, timezone

import pytest

from server.agenten import ablage as agenten
from server.anbieter import tuer as anbieter
from server.anbindungen import tuer as anbindungen
from server.angebote import abholen, ablage, antworten, entwerfen, senden, zuordnen
from server.kern.tuer import firmen_verbindung
from tests.angebote.listen import einzelfahrzeuge, posten


@pytest.fixture
def gesendet(personen, monkeypatch):
    """Zwei Händler haben vor zwei Tagen eine Mail bekommen."""
    chef = personen["nord_inhaber"]
    ablage.ersetze_haendler(chef, [
        {"schluessel": "h/1", "name": "Autohaus König", "marken": ["Opel", "Mercedes"], "max_km": None, "max_jahre": None,
         "emails": ["koenig@autohaus.test"], "felder": {}},
        {"schluessel": "h/2", "name": "Opel Zentrum", "marken": ["Opel", "Mercedes"], "max_km": None, "max_jahre": None,
         "emails": ["einkauf@zentrum.test"], "felder": {}}])
    abholen.nimm_auf(chef, "KW46 Corsa.xlsx", posten(), "hochgeladen")
    asyncio.run(entwerfen.erstelle(chef))
    with firmen_verbindung(chef["firma_id"]) as verbindung:
        verbindung.execute("UPDATE angebot_mails SET status = 'gesendet', gesendet_am = now() - interval '2 days', "
                           "message_id = '<' || id || '@2trde.test>'")
        verbindung.execute("UPDATE angebot_zuordnungen SET status = 'gesendet'")
    monkeypatch.setattr(anbindungen, "gmail_zugang", lambda konto, fach="": ("omar@2trde.test", "pw"))
    return chef


def antwort(von, text, nr, tage=1):
    return {"uid": str(nr), "message_id": f"<a{nr}@x.test>", "von_email": von, "betreff": "Re: KW 46", "text": text,
            "zeit": datetime.now(timezone.utc) - timedelta(days=tage), "anhaenge": [], "antwort_auf": ""}


@pytest.fixture
def ki(monkeypatch):
    async def arbeite(auftrag, daten, form, beilagen=None):
        art = "abmelden" if "keine Mails mehr" in daten["text"] else "interessiert"
        return form(art=art, zusammenfassung=f"Sagt: {daten['text'][:30]}"), {"modell": "claude-sonnet-5-5", "geschaetzt": False,
                                                                                "eingabe": 300, "ausgabe": 40, "cache_gelesen": 0}

    monkeypatch.setattr(anbieter, "arbeite", arbeite)


def test_antworten_einordnen_und_abmelden(gesendet, ki, monkeypatch):
    gesucht = []
    eingang = [antwort("koenig@autohaus.test", "Wir nehmen 5 Corsa, wann lieferbar?", 1),
               antwort("einkauf@zentrum.test", "Bitte keine Mails mehr schicken.", 2),
               antwort("fremd@irgendwer.test", "Werbung", 3),
               antwort("koenig@autohaus.test", "Alte Mail von vor der Liste", 4, tage=5)]

    def mails_von(adresse, passwort, seit, absender, hoechstens=100):
        gesucht.append(sorted(absender))
        return eingang

    monkeypatch.setattr(anbieter.gmail, "mails_von", mails_von)
    assert asyncio.run(antworten.hole(gesendet)) == {"status": "gelesen", "neu": 2}
    assert gesucht == [["einkauf@zentrum.test", "koenig@autohaus.test"]]
    alle = {a["haendler_name"]: a for a in antworten.liste(gesendet)}
    assert set(alle) == {"Autohaus König", "Opel Zentrum"}
    assert alle["Autohaus König"]["art"] == "interessiert" and alle["Opel Zentrum"]["art"] == "abmelden"
    assert antworten.abgemeldet(gesendet) == {"einkauf@zentrum.test"}
    assert asyncio.run(antworten.hole(gesendet))["neu"] == 0                                 # dieselben nicht zweimal
    lauf = next(l for l in agenten.laeufe(gesendet) if l["aufgabe"] == "Antworten der Händler lesen")
    assert lauf["ergebnis"] == "2 neue Antworten: 1 interessiert, 1 abmelden"
    nummer = abholen.nimm_auf(gesendet, "KW45.xlsx", einzelfahrzeuge(), "hochgeladen")       # eine neue Liste …
    assert [p["name"] for p in zuordnen.passende(gesendet, nummer)] == ["Autohaus König"]   # … nicht mehr an den Abgemeldeten
    assert antworten.erledige(gesendet, alle["Autohaus König"]["id"])
    assert [a["haendler_name"] for a in antworten.liste(gesendet, nur_offene=True)] == ["Opel Zentrum"]


def test_ohne_gesendete_mails_oder_gmail_nichts_zu_tun(personen, monkeypatch):
    assert asyncio.run(antworten.hole(personen["nord_inhaber"])) == {"status": "nichts_zu_tun", "neu": 0}


def test_abmelden_verwirft_offene_entwuerfe(gesendet, ki, monkeypatch):
    with firmen_verbindung(gesendet["firma_id"]) as verbindung:
        verbindung.execute("UPDATE angebot_mails SET status = 'entwurf' WHERE an = 'einkauf@zentrum.test'")
    mail = antwort("einkauf@zentrum.test", "Bitte keine Mails mehr.", 9)
    antworten.speichere(gesendet, mail, {"id": None, "haendler_id": None, "haendler_name": "Opel Zentrum"},
                        antworten.Einordnung(art="abmelden", zusammenfassung="Will keine Listen mehr"))
    assert all(m["an"] != "einkauf@zentrum.test" for m in senden.liste(gesendet))
