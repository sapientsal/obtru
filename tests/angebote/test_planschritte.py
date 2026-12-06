import asyncio

import pytest

from server.anbieter import tuer as anbieter
from server.angebote import abholen, ablage, entwerfen, planschritte, senden
from tests.angebote.listen import posten


@pytest.fixture
def entwuerfe(personen):
    chef = personen["nord_inhaber"]
    ablage.ersetze_haendler(chef, [
        {"schluessel": "h/1", "name": "Allcars-Eu GmbH", "marken": ["Opel"], "max_km": None, "max_jahre": None,
         "emails": ["jan.lehner@allcars-eu.de"], "ansprechpartner": "Jan Lehner", "felder": {}},
        {"schluessel": "h/2", "name": "Autohaus König", "marken": ["Opel"], "max_km": None, "max_jahre": None,
         "emails": ["k@koenig.test"], "felder": {}}])
    abholen.nimm_auf(chef, "KW46 Corsa.xlsx", posten(), "hochgeladen")
    asyncio.run(entwerfen.erstelle(chef))
    return chef


def test_schritte_sind_angemeldet_und_senden_fehlt():
    arten = [art for art, *_ in planschritte.PLANSCHRITTE]
    assert "zum_senden_vorlegen" in arten and not any("send" in art and art != "zum_senden_vorlegen" for art in arten)


def test_weglassen_vorlegen_und_anpassen(entwuerfe, monkeypatch):
    umgebung = {"gesagt": ["Bei Allcars noch dazu: sofort verfügbar"], "sprich": print, "zeige": (gezeigt := []).append}
    assert asyncio.run(planschritte.haendler_weglassen(entwuerfe, {"haendler": "König"}, umgebung)) == "Mail an Autohaus König verworfen"
    with pytest.raises(ValueError, match="keinen eindeutigen Entwurf"):
        asyncio.run(planschritte.haendler_weglassen(entwuerfe, {"haendler": "Toyota"}, umgebung))

    async def arbeite(auftrag, daten, form, beilagen=None):
        return form(betreff=daten["betreff"], text=daten["text"] + "\nSofort verfügbar."), {
            "modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 10, "ausgabe": 10, "cache_gelesen": 0}

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    assert asyncio.run(planschritte.mail_anpassen(entwuerfe, {"haendler": "Allcars", "wunsch": "sofort verfügbar"}, umgebung)) == \
        "Mail an Allcars-Eu GmbH angepasst"
    assert senden.liste(entwuerfe)[0]["text"].endswith("Sofort verfügbar.")
    assert "1 Mails liegen zum Senden bereit" in asyncio.run(planschritte.zum_senden_vorlegen(entwuerfe, {}, umgebung))
    assert gezeigt[0]["art"] == "freigabe" and len(gezeigt[0]["mails"]) == 1


def test_listen_holen_ohne_gmail_sagt_warum(personen):
    with pytest.raises(ValueError, match="Gmail ist nicht verbunden"):
        asyncio.run(planschritte.listen_holen(personen["nord_inhaber"], {}, {"gesagt": []}))
