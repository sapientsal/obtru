import asyncio

import pytest

from server.anbieter import tuer as anbieter
from server.angebote import ablage as angebote
from server.kern import protokoll
from server.sprache import aussprache

VERBRAUCH = {"modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 300, "ausgabe": 80, "cache_gelesen": 0}


def test_schwierige_woerter_finden():
    begriffe = ["BYD Seal U DM-i Boost", "2trde GmbH", "Mercedes-Benz A250e", "HubSpot", "Opel Corsa", "KW 48", "PHEV", "Autohaus König"]
    assert aussprache.kandidaten(begriffe) == ["BYD", "2trde", "A250e", "HubSpot", "PHEV"]


def test_zurueckhoeren_passt():
    assert aussprache.passt("BYD.", ["BYD", "Bi Wai Di"]) and aussprache.passt("bi wai di", ["BYD", "Bi Wai Di"])
    assert not aussprache.passt("Büd", ["BYD", "Bi Wai Di"]) and not aussprache.passt("", ["BYD"])


@pytest.fixture
def daten(personen):
    chef = personen["nord_inhaber"]
    angebote.ersetze_haendler(chef, [{"schluessel": "h/1", "name": "BYD Autohaus", "marken": ["BYD"], "max_km": None, "max_jahre": None,
                                      "emails": [], "ansprechpartner": "Jan Lehner", "felder": {}}])
    return chef


def test_lernen_mit_vorschlag_und_pruefung(daten, monkeypatch):
    async def arbeite(auftrag, eingabe, form, beilagen=None):
        assert set(eingabe["woerter"]) >= {"BYD", "HubSpot"}
        return form(woerter=[aussprache.Vorschlag(wort="BYD", gesagt="Bi Wai Di"), aussprache.Vorschlag(wort="HubSpot", gesagt="HubSpot"),
                             aussprache.Vorschlag(wort="Erfunden", gesagt="x")]), VERBRAUCH

    gehoert = {"BYD": "Büd", "Bi Wai Di": "BYD"}

    async def sprich_und_hoere(text, stimme=None, modell=None):
        return gehoert[text]

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    monkeypatch.setattr(anbieter, "sprich_und_hoere", sprich_und_hoere)
    assert asyncio.run(aussprache.lerne(daten)) == {"gelernt": 2}
    assert aussprache.woerterbuch(daten) == {"BYD": "Bi Wai Di"}                       # HubSpot sagt die Stimme schon richtig
    eintrag = next(e for e in aussprache.eintraege(daten) if e["wort"] == "BYD")
    assert (eintrag["quelle"], eintrag["gehoert"]) == ("ki", "BYD")
    assert asyncio.run(aussprache.lerne(daten)) == {"gelernt": 0}                       # schon bekannt: nichts Neues
    woerter = aussprache.schluesselwoerter(daten)
    assert woerter[:2] == ["BYD", "HubSpot"] and "Jan Lehner" in woerter and "inhaber nord" in woerter
    assert any(e["aktion"] == "aussprache_gelernt" for e in protokoll.lies(daten))


def test_stimme_sagt_es_schon_richtig(daten, monkeypatch):
    async def sprich_und_hoere(text, stimme=None, modell=None):
        return "BYD"

    monkeypatch.setattr(anbieter, "sprich_und_hoere", sprich_und_hoere)
    assert asyncio.run(aussprache._pruefe("BYD", "Bi Wai Di")) == ("BYD", "BYD")


def test_korrektur_im_gespraech_gilt_sofort_und_vor_der_ki(daten):
    aussprache.merke(daten, "BYD", "Bi Wai Di", "ki")
    woerter = aussprache.woerterbuch(daten)
    assert aussprache.aus_gespraech(daten, "Ich merke mir: BYD spricht man Be Ypsilon De.", woerter)
    assert woerter["BYD"] == "Be Ypsilon De" and aussprache.woerterbuch(daten)["BYD"] == "Be Ypsilon De"
    aussprache.merke(daten, "BYD", "Bi Wai Di", "ki")                                      # die KI überschreibt die Person nicht
    assert aussprache.woerterbuch(daten)["BYD"] == "Be Ypsilon De"
    assert aussprache.aus_gespraech(daten, "Ich merke mir: „2trde“ sagt man „Tu Trejd“.", woerter) and woerter["2trde"] == "Tu Trejd"
    assert not aussprache.aus_gespraech(daten, "Gern, das merke ich mir.", woerter)
    assert aussprache.vergiss(daten, "2trde") and not aussprache.vergiss(daten, "2trde")


def test_wissen_nennt_begriffe_und_korrektur(daten):
    text = aussprache.als_text(daten)
    assert "BYD Autohaus" in text and "„Ich merke mir:" in text
