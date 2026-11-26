from server.anbieter import tuer as anbieter
from server.sprache import pruefung
from tests.sprache.hilfe import FalscherDenker, FalscherSprecher, FalscherZuhoerer


async def test_jeder_anbieter_wird_einzeln_geprueft(monkeypatch):
    zuhoerer = FalscherZuhoerer()

    async def baue_sprecher(stimme, modell, laufend):
        return FalscherSprecher()

    def baue_denker(name):
        if name == "openai":
            raise anbieter.AnbieterFehler("OPENAI_API_KEY fehlt")
        return FalscherDenker()

    monkeypatch.setattr(anbieter, "baue_zuhoerer", lambda voreilig: zuhoerer)
    monkeypatch.setattr(anbieter, "baue_sprecher", baue_sprecher)
    monkeypatch.setattr(anbieter, "baue_denker", baue_denker)
    ergebnis = await pruefung.pruefe_alle()
    assert ergebnis["zuhoeren"]["bereit"] and zuhoerer.verbunden and zuhoerer.geschlossen
    assert ergebnis["sprechen_laufend"]["hinweis"].startswith("erster Ton")
    assert ergebnis["sprechen_satzweise"]["bereit"] and ergebnis["kopf_claude_warm"]["bereit"]
    assert ergebnis["kopf_claude"]["hinweis"] == "erstes Wort: Guten Morgen."
    assert ergebnis["kopf_openai"] == {"bereit": False, "fehler": "OPENAI_API_KEY fehlt"}
