import asyncio

import pytest

from server.agenten import ablage as agenten
from server.anbieter import tuer as anbieter
from server.angebote import abholen, ablage, anpassen, entwerfen, senden
from tests.angebote.listen import posten

MAILS = [{"id": 1, "haendler_name": "Allcars-Eu GmbH", "ansprechpartner": "Jan Lehner"},
         {"id": 2, "haendler_name": "Alois Mössbauer GmbH", "ansprechpartner": "Carina Häcker"},
         {"id": 3, "haendler_name": "W. + K. Automobil Handelsgesellschaft mbH.", "ansprechpartner": ""},
         {"id": 4, "haendler_name": "Autohaus König GmbH", "ansprechpartner": ""},
         {"id": 5, "haendler_name": "Autocenter König & Platen", "ansprechpartner": ""}]


def test_haendler_ungefaehr_finden():
    assert anpassen.finde(MAILS, "Allcars")["id"] == 1
    assert anpassen.finde(MAILS, "allcars eu")["id"] == 1
    assert anpassen.finde(MAILS, "Mössbauer")["id"] == 2 and anpassen.finde(MAILS, "Moessbauer")["id"] == 2
    assert anpassen.finde(MAILS, "Jan Lehner")["id"] == 1
    assert anpassen.finde(MAILS, "W. + K. Automobil")["id"] == 3
    assert anpassen.finde(MAILS, "König") is None                  # zwei Händler heißen so: nachfragen statt raten
    assert anpassen.finde(MAILS, "Toyota Zentrum") is None and anpassen.finde(MAILS, "GmbH") is None


@pytest.fixture
def entwuerfe(personen, monkeypatch):
    chef = personen["nord_inhaber"]
    ablage.ersetze_haendler(chef, [
        {"schluessel": "h/1", "name": "Allcars-Eu GmbH", "marken": ["Opel"], "max_km": None, "max_jahre": None,
         "emails": ["jan.lehner@allcars-eu.de"], "ansprechpartner": "Jan Lehner", "felder": {}},
        {"schluessel": "h/2", "name": "Alois Mössbauer GmbH", "marken": ["Opel"], "max_km": None, "max_jahre": None,
         "emails": ["carina.haecker@moessbauer.de"], "ansprechpartner": "Carina Häcker", "felder": {}}])
    abholen.nimm_auf(chef, "KW46 Corsa.xlsx", posten(), "hochgeladen")
    asyncio.run(entwerfen.erstelle(chef))
    return chef


def _sprich(konto, antwort, gesagt=()):
    gesprochen, gezeigt = [], []

    async def ablauf():
        erkannt = anpassen.aus_gespraech(konto, antwort, list(gesagt), gesprochen.append, gezeigt.append)
        await asyncio.sleep(0.2)
        return erkannt

    return asyncio.run(ablauf()), gesprochen, gezeigt


def test_eine_mail_per_sprache_anpassen(entwuerfe, monkeypatch):
    erhalten = []

    async def arbeite(auftrag, daten, form, beilagen=None):
        erhalten.append(daten)
        return form(betreff=daten["betreff"], text=daten["text"] + "\n\nDie Fiat sind sofort verfügbar."), {
            "modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 500, "ausgabe": 100, "cache_gelesen": 0}

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    erkannt, gesprochen, _ = _sprich(entwuerfe, "Ich passe die Mail an Allcars an.", ["Bei Allcars schreib dazu, die Fiat sind sofort da"])
    assert erkannt and erhalten[0]["wunsch"] == ["Bei Allcars schreib dazu, die Fiat sind sofort da"]
    mail = next(m for m in senden.liste(entwuerfe) if m["haendler_name"] == "Allcars-Eu GmbH")
    assert mail["text"].endswith("sofort verfügbar.") and mail["bearbeitet"] and "ist angepasst" in gesprochen[0]
    lauf = agenten.laeufe(entwuerfe)[0]
    assert (lauf["agent"], lauf["aufgabe"], lauf["status"]) == ("schreib", "Mail an Allcars-Eu GmbH anpassen", "fertig")


def test_weglassen_vorlesen_und_zum_senden_hinlegen(entwuerfe):
    erkannt, gesprochen, _ = _sprich(entwuerfe, "Ich lese dir die Mail an Mössbauer vor.")
    assert erkannt and gesprochen[0].startswith("Lies diese Mail an Alois Mössbauer GmbH jetzt vor") and "Corsa" in gesprochen[0]
    _, _, gezeigt = _sprich(entwuerfe, "Ich lege dir die Mails zum Senden hin. Tipp auf Ja.")
    assert gezeigt[0]["art"] == "freigabe" and len(gezeigt[0]["mails"]) == 2 and gezeigt[0]["text"] == "2 Mails an 2 Händler senden?"
    _, _, gezeigt = _sprich(entwuerfe, "Ich lege dir die Mail an Jan Lehner zum Senden hin.")
    assert gezeigt[0]["text"] == "Die Mail an Allcars-Eu GmbH senden?" and len(gezeigt[0]["mails"]) == 1
    _, gesprochen, _ = _sprich(entwuerfe, "Ich lasse Mössbauer diesmal weg.")
    assert "verworfen" in gesprochen[0] and [m["haendler_name"] for m in senden.liste(entwuerfe)] == ["Allcars-Eu GmbH"]
    _, gesprochen, _ = _sprich(entwuerfe, "Ich passe die Mail an Toyota Zentrum an.")
    assert "keinen eindeutigen Entwurf" in gesprochen[0]
    assert _sprich(entwuerfe, "Gern, das mache ich.")[0] is False
