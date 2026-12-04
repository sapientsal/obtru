from datetime import date

from server.anbieter import tuer as anbieter
from server.vertrieb import probe
from server.vertrieb.erfassen import Gefunden, Kennzahl

VERBRAUCH = {"modell": "m", "geschaetzt": False, "eingabe": 1, "ausgabe": 1, "cache_gelesen": 0}


async def test_probe_bewertet_richtig_und_falsch(monkeypatch):
    antworten = [
        [Kennzahl(schluessel="vertraege_tag", zeitraum="2026-11-26", wert=15), Kennzahl(schluessel="umsatz_tag", zeitraum="2026-11-26", wert=2776),
         Kennzahl(schluessel="vertraege_tag", zeitraum="2026-11-27", wert=2), Kennzahl(schluessel="umsatz_tag", zeitraum="2026-11-27", wert=0)],
        [Kennzahl(schluessel="vertraege_tag", zeitraum="2026-11-26", wert=4)],                      # Teamzahl statt Gesamt
    ]

    async def arbeite(auftrag, daten, form, beilagen=None):
        assert daten["heute"] == probe.HEUTE.isoformat() and len(daten["seiten"]) == 2
        return Gefunden(kennzahlen=antworten.pop(0)), VERBRAUCH

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    gut = await probe.pruefe()
    assert gut["bestanden"] and gut["fehlt"] == [] and len(gut["gefunden"]) == 4
    schlecht = await probe.pruefe()
    assert not schlecht["bestanden"] and "vertraege_tag 2026-11-26: 4.0" in schlecht["falsch"] and len(schlecht["fehlt"]) == 4
    assert probe.ERWARTET[("vertraege_tag", date(2026, 11, 26))] == 15
