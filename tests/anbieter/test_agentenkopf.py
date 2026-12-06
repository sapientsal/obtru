from types import SimpleNamespace

import anthropic
import httpx
import pytest

from server.anbieter import agentenkopf
from server.anbieter.form import AnbieterFehler

WERKZEUGE = [{"name": "klicke", "description": "Klickt eine Stelle an.", "input_schema": {"type": "object", "properties": {"stelle": {"type": "integer"}}}}]


class Kunde:
    def __init__(self, inhalt, grund="tool_use"):
        self.inhalt, self.grund, self.aufrufe, self.messages = inhalt, grund, [], self

    def with_options(self, **werte):
        return self

    async def create(self, **werte):
        self.aufrufe.append(werte)
        if isinstance(self.inhalt, Exception):
            raise self.inhalt
        return SimpleNamespace(content=self.inhalt, stop_reason=self.grund,
                               usage=SimpleNamespace(input_tokens=300, output_tokens=40, cache_read_input_tokens=5000, cache_creation_input_tokens=700))


async def test_eine_runde_gibt_aufrufe_und_verbrauch_zurueck(monkeypatch):
    kunde = Kunde([SimpleNamespace(type="thinking", thinking=""), SimpleNamespace(type="text", text=" Ich öffne die Buchung. "),
                   SimpleNamespace(type="tool_use", id="a1", name="klicke", input={"stelle": 4})])
    monkeypatch.setattr(agentenkopf, "kunde", lambda: kunde)
    verlauf = [{"role": "user", "content": [{"type": "text", "text": "Aufgabe"}]},
               {"role": "assistant", "content": [{"type": "tool_use", "id": "a0", "name": "klicke", "input": {"stelle": 1}}]},
               {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "a0", "content": "angeklickt"}]}]
    beitrag, aufrufe, text, verbrauch = await agentenkopf.runde("Du bist Obtru.", WERKZEUGE, verlauf)
    assert aufrufe == [{"id": "a1", "name": "klicke", "eingabe": {"stelle": 4}}] and text == "Ich öffne die Buchung."
    assert [b["type"] for b in beitrag] == ["text", "tool_use"]                 # Gedanken gehen nicht in den Verlauf zurück
    assert verbrauch == {"modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 300, "ausgabe": 40, "cache_gelesen": 5000, "cache_geschrieben": 700}
    gesendet = kunde.aufrufe[0]
    assert gesendet["tool_choice"] == {"type": "auto"} and gesendet["output_config"] == {"effort": "medium"}
    assert gesendet["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert gesendet["messages"][1]["content"][-1]["cache_control"] == {"type": "ephemeral"}      # die Marke am letzten eigenen Beitrag
    assert "cache_control" not in verlauf[1]["content"][-1]                                       # das Original bleibt unberührt


async def test_letzte_runde_ohne_werkzeuge_und_pannen(monkeypatch):
    kunde = Kunde([SimpleNamespace(type="text", text="Ich bin nicht fertig geworden.")], "end_turn")
    monkeypatch.setattr(agentenkopf, "kunde", lambda: kunde)
    beitrag, aufrufe, text, _ = await agentenkopf.runde("Du bist Obtru.", WERKZEUGE, [{"role": "user", "content": "Aufgabe"}], letzte=True)
    assert aufrufe == [] and text == "Ich bin nicht fertig geworden." and kunde.aufrufe[0]["tool_choice"] == {"type": "none"}
    monkeypatch.setattr(agentenkopf, "kunde", lambda: Kunde([], "refusal"))
    with pytest.raises(AnbieterFehler):
        await agentenkopf.runde("Du bist Obtru.", WERKZEUGE, [{"role": "user", "content": "Aufgabe"}])
    panne = anthropic.APIConnectionError(request=httpx.Request("POST", "https://api.anthropic.com/v1/messages"))
    monkeypatch.setattr(agentenkopf, "kunde", lambda: Kunde(panne))
    with pytest.raises(AnbieterFehler):
        await agentenkopf.runde("Du bist Obtru.", WERKZEUGE, [{"role": "user", "content": "Aufgabe"}])
