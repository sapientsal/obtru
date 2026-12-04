import asyncio

from server.recherche import gespraech, suchen


def test_anweisung_und_wissen():
    text = gespraech.anweisung("Wetter?", {"text": "4 Grad.", "quellen": [{"url": "https://wetter.de", "titel": "wetter.de"}]})
    assert "4 Grad." in text and "Quellen: wetter.de" in text and "ehrlich" in text
    assert "ohne eindeutige Quelle" in gespraech.anweisung("x", {"text": "y", "quellen": []})
    assert "„Ich schaue kurz im Internet nach.“" in gespraech.als_text({})


async def test_fester_satz_sucht_und_fehler_werden_gesagt(monkeypatch):
    antworten = [{"text": "4 Grad.", "quellen": []}, suchen.GrenzeErreicht("leer"), RuntimeError("weg")]

    async def frage(konto, frage_, vorher):
        wert = antworten.pop(0)
        if isinstance(wert, Exception):
            raise wert
        return wert

    monkeypatch.setattr(suchen, "frage", frage)
    gesagt = []
    assert not gespraech.aus_gespraech({}, "Gern.", "?", [], gesagt.append)
    for _ in range(3):
        assert gespraech.aus_gespraech({}, "Ich schaue kurz im Internet nach.", "Wetter?", [], gesagt.append)
        await asyncio.sleep(0.02)
    assert "4 Grad." in gesagt[0] and "aufgebraucht" in gesagt[1] and "nicht geklappt" in gesagt[2]
