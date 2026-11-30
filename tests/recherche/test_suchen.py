from datetime import datetime

import pytest

from server.anbieter import tuer as anbieter
from server.kern import protokoll
from server.recherche import suchen


def test_zeit_und_kosten():
    assert suchen.jetzt_text(datetime(2026, 11, 30, 9, 5)) == {"wochentag": "Montag", "datum": "30.11.2026", "uhrzeit": "09:05"}
    assert suchen.kosten({"modell": "claude-haiku-5-5", "eingabe": 0, "ausgabe": 0, "suchen": 3}) == 30_000


async def test_recherchieren_bucht_und_haelt_fest(personen, monkeypatch):
    chef, gesehen = personen["nord_inhaber"], {}

    async def suche(auftrag, frage, hoechstens, max_tokens, gesperrt=(), hoechstens_lesen=None):
        gesehen.update(auftrag=auftrag, frage=frage, hoechstens=hoechstens)
        return {"text": "Morgen 4 Grad.", "quellen": [{"url": "https://wetter.de", "titel": "wetter.de"}],
                "verbrauch": {"modell": "claude-sonnet-5-5", "eingabe": 10, "ausgabe": 5, "cache_gelesen": 0, "suchen": 2}}

    monkeypatch.setattr(anbieter.websuche, "suche", suche)
    ergebnis = await suchen.frage(chef, "Wetter morgen in Göttingen?", ["Ich fahre morgen nach Göttingen."])
    assert ergebnis == {"text": "Morgen 4 Grad.", "quellen": [{"url": "https://wetter.de", "titel": "wetter.de"}],
                        "kosten_mikro": ergebnis["kosten_mikro"]} and ergebnis["kosten_mikro"] >= 20_000
    assert "Ohne Ortsangabe gilt Deutschland" in gesehen["auftrag"] and "Zuvor im Gespräch" in gesehen["frage"] and gesehen["hoechstens"] == 4
    eintrag = protokoll.lies(chef)[0]
    assert (eintrag["modul"], eintrag["aktion"]) == ("recherche", "gesucht") and eintrag["kosten_mikro"] >= 20_000


async def test_ohne_kontingent_keine_suche(personen, monkeypatch):
    monkeypatch.setattr(suchen, "grenze_erreicht", lambda firma, art: True)
    with pytest.raises(suchen.GrenzeErreicht):
        await suchen.recherchiere(personen["nord_inhaber"], "x", "y")
