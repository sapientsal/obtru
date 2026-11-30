from types import SimpleNamespace as N

import anthropic
import httpx
import pytest

from server.anbieter import websuche
from server.anbieter.form import AnbieterFehler


def antwort(stop, inhalt, suchen=1):
    return N(stop_reason=stop, content=inhalt, usage=N(input_tokens=100, output_tokens=20, cache_read_input_tokens=0,
                                                         server_tool_use=N(web_search_requests=suchen)))


@pytest.fixture
def modell(monkeypatch):
    gerufen, antworten = [], []

    class Nachrichten:
        async def create(self, **k):
            gerufen.append(k)
            return antworten.pop(0)

    class Kunde:
        messages = Nachrichten()

        def with_options(self, **k):
            return self

    monkeypatch.setattr(websuche, "kunde", lambda: Kunde())
    return gerufen, antworten


async def test_suchen_fortsetzen_quellen_und_verbrauch(modell):
    gerufen, antworten = modell
    zitat = N(url="https://wetter.de/goettingen", title="Wetter Göttingen")
    antworten += [antwort("pause_turn", [N(type="server_tool_use")], 2),
                  antwort("end_turn", [N(type="text", text="Morgen 4 Grad, ", citations=[zitat]), N(type="text", text="Regen.", citations=None)], 1)]
    ergebnis = await websuche.suche("Antworte kurz.", "Wetter morgen in Göttingen?", hoechstens_suchen=3)
    assert ergebnis["text"] == "Morgen 4 Grad, Regen." and ergebnis["quellen"] == [{"url": "https://wetter.de/goettingen", "titel": "Wetter Göttingen"}]
    assert ergebnis["verbrauch"]["suchen"] == 3 and ergebnis["verbrauch"]["eingabe"] == 200
    assert gerufen[0]["tools"][0]["type"] == "web_search_20260209" and gerufen[0]["tools"][0]["max_uses"] == 3
    assert gerufen[0]["tools"][0]["user_location"]["country"] == "DE" and gerufen[1]["messages"][-1]["role"] == "assistant"


async def test_ohne_zitate_die_gefundenen_seiten(modell):
    _, antworten = modell
    treffer = N(type="web_search_tool_result", content=[N(url="https://a.test", title="A"), N(url="https://a.test", title="A")])
    antworten.append(antwort("end_turn", [treffer, N(type="text", text="Gefunden.")]))
    assert (await websuche.suche("x", "y"))["quellen"] == [{"url": "https://a.test", "titel": "A"}]


async def test_fehler(modell, monkeypatch):
    _, antworten = modell
    antworten.append(antwort("end_turn", [N(type="text", text="  ")]))
    with pytest.raises(AnbieterFehler):
        await websuche.suche("x", "y")

    class Kaputt:
        class messages:
            @staticmethod
            async def create(**k):
                raise anthropic.APIConnectionError(request=httpx.Request("POST", "https://api.anthropic.com"))

        def with_options(self, **k):
            return self

    monkeypatch.setattr(websuche, "kunde", lambda: Kaputt())
    with pytest.raises(AnbieterFehler, match="Websuche"):
        await websuche.suche("x", "y")


def test_gesperrte_bereiche_gelten_fuer_suchen_und_lesen():
    offen, zu = websuche.werkzeuge(3), websuche.werkzeuge(3, ("linkedin.com", "xing.com"))
    assert all("blocked_domains" not in w for w in offen)
    assert [w["blocked_domains"] for w in zu] == [["linkedin.com", "xing.com"]] * 2 and zu[0]["max_uses"] == 3
    assert [w["max_uses"] for w in websuche.werkzeuge(4, hoechstens_lesen=10)] == [4, 10]
