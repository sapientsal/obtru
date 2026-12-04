from types import SimpleNamespace

import anthropic
import pytest

from server.anbieter import werkzeugkopf
from server.anbieter.form import AnbieterFehler

WERKZEUGE = [{"name": "postfach_suchen", "description": "Sucht im Postfach.", "input_schema": {"type": "object", "properties": {"von": {"type": "string"}}}}]


def text(inhalt):
    return SimpleNamespace(type="text", text=inhalt)


def aufruf(nummer, name, eingabe):
    return SimpleNamespace(type="tool_use", id=nummer, name=name, input=eingabe)


class Kunde:
    """Ein nachgestelltes Modell: gibt der Reihe nach die vorbereiteten Antworten zurück."""

    def __init__(self, antworten):
        self.antworten, self.aufrufe, self.optionen = list(antworten), [], {}
        self.messages = self

    def with_options(self, **werte):
        self.optionen = werte
        return self

    async def create(self, **werte):
        self.aufrufe.append({**werte, "messages": list(werte["messages"])})
        inhalt, grund = self.antworten.pop(0)
        if isinstance(inhalt, Exception):
            raise inhalt
        return SimpleNamespace(content=inhalt, stop_reason=grund, usage=SimpleNamespace(input_tokens=1000, output_tokens=50, cache_read_input_tokens=200))


async def test_erst_nachsehen_dann_antworten(monkeypatch):
    kunde = Kunde([([text("Ich sehe nach."), aufruf("a1", "postfach_suchen", {"von": "Omar"})], "tool_use"),
                   ([text("Omar hat am Montag geschrieben.")], "end_turn")])
    monkeypatch.setattr(werkzeugkopf, "kunde", lambda: kunde)
    gerufen = []

    async def fuehre_aus(name, eingabe):
        gerufen.append((name, eingabe))
        return "1 Mail: von Omar am 30.11., Zahlen vom November" + "x" * 9000

    antwort, verbrauch, benutzt = await werkzeugkopf.arbeite_mit_werkzeugen("Du bist Obtru.", [{"role": "user", "content": "Ist was von Omar gekommen?"}], WERKZEUGE, fuehre_aus)
    assert antwort == "Omar hat am Montag geschrieben." and benutzt == ["postfach_suchen"] and gerufen == [("postfach_suchen", {"von": "Omar"})]
    assert verbrauch == {"modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 2000, "ausgabe": 100, "cache_gelesen": 400}
    erster, zweiter = kunde.aufrufe
    assert erster["model"] == "claude-sonnet-5-5" and erster["tools"] == WERKZEUGE and erster["tool_choice"] == {"type": "auto"}
    assert erster["system"][0]["text"] == "Du bist Obtru." and erster["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert len(erster["messages"]) == 1 and len(zweiter["messages"]) == 3
    assert zweiter["messages"][1] == {"role": "assistant", "content": [{"type": "text", "text": "Ich sehe nach."},
                                                                      {"type": "tool_use", "id": "a1", "name": "postfach_suchen", "input": {"von": "Omar"}}]}
    ergebnis = zweiter["messages"][2]["content"][0]
    assert (ergebnis["type"], ergebnis["tool_use_id"]) == ("tool_result", "a1") and len(ergebnis["content"]) == werkzeugkopf.MAX_ERGEBNIS_ZEICHEN


async def test_fehler_eines_werkzeugs_geht_als_auskunft_zurueck_und_die_runden_sind_begrenzt(monkeypatch):
    endlos = [([aufruf(f"a{n}", "postfach_suchen", {})], "tool_use") for n in range(3)] + [([text("Mehr finde ich nicht.")], "end_turn")]
    kunde = Kunde(endlos)
    monkeypatch.setattr(werkzeugkopf, "kunde", lambda: kunde)

    async def kaputt(name, eingabe):
        raise RuntimeError("Postfach nicht erreichbar")

    antwort, _, benutzt = await werkzeugkopf.arbeite_mit_werkzeugen("x", [{"role": "user", "content": "y"}], WERKZEUGE, kaputt, hoechstens_runden=3)
    assert antwort == "Mehr finde ich nicht." and len(benutzt) == 3
    assert kunde.aufrufe[1]["messages"][2]["content"][0]["content"] == "Das hat nicht geklappt: Postfach nicht erreichbar"
    assert kunde.aufrufe[-1]["tool_choice"] == {"type": "none"}                       # in der letzten Runde muss er antworten


async def test_pannen_des_anbieters(monkeypatch):
    async def nichts(name, eingabe):
        return ""

    for antworten in ([([text("")], "end_turn")], [([text("nein")], "refusal")],
                      [(anthropic.APIError("kaputt", request=None, body=None), "")]):
        monkeypatch.setattr(werkzeugkopf, "kunde", lambda antworten=antworten: Kunde(antworten))
        with pytest.raises(AnbieterFehler, match="Starker Kopf"):
            await werkzeugkopf.arbeite_mit_werkzeugen("x", [{"role": "user", "content": "y"}], WERKZEUGE, nichts)
