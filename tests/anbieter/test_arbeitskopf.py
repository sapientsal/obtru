from types import SimpleNamespace

import pytest
from pydantic import BaseModel

from server.anbieter import arbeitskopf
from server.anbieter.form import AnbieterFehler


class Ergebnis(BaseModel):
    punkte: list[str]


class Kunde:
    def __init__(self, stop_reason="end_turn"):
        self.aufruf, self.optionen, self.stop_reason = {}, {}, stop_reason
        self.beta = SimpleNamespace(messages=self)

    def with_options(self, **werte):
        self.optionen = werte
        return self

    async def parse(self, **werte):
        self.aufruf = werte
        return SimpleNamespace(stop_reason=self.stop_reason, parsed_output=Ergebnis(punkte=["a"]),
                               usage=SimpleNamespace(input_tokens=900, output_tokens=40, cache_read_input_tokens=100))


async def test_ergebnis_in_fester_form_mit_verbrauch(monkeypatch):
    kunde = Kunde()
    monkeypatch.setattr(arbeitskopf, "kunde", lambda: kunde)
    ergebnis, verbrauch = await arbeitskopf.arbeite("Sortiere.", {"text": "Größe"}, Ergebnis)
    assert ergebnis.punkte == ["a"]
    assert verbrauch == {"modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 900, "ausgabe": 40, "cache_gelesen": 100}
    assert kunde.aufruf["model"] == "claude-sonnet-5-5" and kunde.aufruf["output_format"] is Ergebnis
    assert kunde.aufruf["system"] == "Sortiere." and "Größe" in kunde.aufruf["messages"][0]["content"]
    assert kunde.aufruf["fallbacks"] == "default" and kunde.aufruf["output_config"] == {"effort": "medium"}
    assert "thinking" not in kunde.aufruf            # der Arbeitskopf darf nachdenken
    assert kunde.optionen["timeout"] >= 120


async def test_ablehnung_wird_als_fehler_gemeldet(monkeypatch):
    monkeypatch.setattr(arbeitskopf, "kunde", lambda: Kunde(stop_reason="refusal"))
    with pytest.raises(AnbieterFehler, match="kein Ergebnis"):
        await arbeitskopf.arbeite("Sortiere.", {}, Ergebnis)
