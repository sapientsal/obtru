import asyncio

from server.anbieter import tuer as anbieter
from server.sprache import aussprache, hoertest


def test_bewerten_mit_gleichen_zahlen_auf_beiden_seiten():
    gleich = hoertest.bewerte("In KW 48 kamen 495 BYD ab 27.800 €.", "In Kalenderwoche 48 kamen 495 BYD ab 27800 Euro", {})
    assert gleich["treffer"] >= 95 and gleich["fehlt"] == []
    schlecht = hoertest.bewerte("In KW 48 kamen 495 BYD ab 27.800 €.", "In Kalenderwoche kamen Büd ab Euro", {})
    assert schlecht["treffer"] < 70 and "achtundvierzig" in schlecht["fehlt"] and "byd" in schlecht["fehlt"]


def test_pruefen_spricht_sprechbar_und_vergleicht(personen, monkeypatch):
    chef = personen["nord_inhaber"]
    aussprache.merke(chef, "BYD", "Bi Wai Di", "ki")
    gesprochen = []

    async def sprich_und_hoere(text, stimme=None, modell=None):
        gesprochen.append((text, modell))
        return "Fünf BYD"

    monkeypatch.setattr(anbieter, "sprich_und_hoere", sprich_und_hoere)
    ergebnis = asyncio.run(hoertest.pruefe(chef, ["5 BYD", " "], "eleven_v4_turbo"))
    assert gesprochen == [("fünf Bi Wai Di", "eleven_v4_turbo")]
    assert ergebnis["modell"] == "eleven_v4_turbo" and ergebnis["saetze"][0]["treffer"] == 100 and ergebnis["mittel"] == 100
