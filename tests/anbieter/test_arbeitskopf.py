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


async def test_beilagen_kommen_vor_die_daten_und_unlesbares_faellt_weg(monkeypatch):
    kunde = Kunde()
    monkeypatch.setattr(arbeitskopf, "kunde", lambda: kunde)
    beilagen = [{"name": "Einwilligung.pdf", "typ": "application/pdf", "daten": b"%PDF-1.4"},
                {"name": "Foto.png", "typ": "image/png", "daten": b"\x89PNG"},
                {"name": "Liste.csv", "typ": "text/csv", "daten": "Gebiet;Häuser\nNord;12".encode()},
                {"name": "Vertrag.docx", "typ": "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "daten": b"PK"}]
    await arbeitskopf.arbeite("Lies.", {"frage": "x"}, Ergebnis, beilagen)
    inhalt = kunde.aufruf["messages"][0]["content"]
    arten = [teil["type"] for teil in inhalt]
    assert arten == ["text", "document", "text", "image", "text", "text", "text"]
    assert inhalt[0]["text"] == "Beilage „Einwilligung.pdf“:" and inhalt[1]["source"] == {"type": "base64", "media_type": "application/pdf", "data": "JVBERi0xLjQ="}
    assert inhalt[5]["text"] == "Gebiet;Häuser\nNord;12" and '"frage": "x"' in inhalt[6]["text"]
    assert "Vertrag.docx" not in str(inhalt)
    assert arbeitskopf.lesbar("application/pdf") and not arbeitskopf.lesbar("application/zip")


def test_muehe_laesst_sich_waehlen():
    """Viele kleine Entscheidungen (Browser-Agent) laufen mit weniger Grübeln; alles andere bleibt bei medium."""
    import inspect

    from server.anbieter import arbeitskopf

    assert inspect.signature(arbeitskopf.arbeite).parameters["muehe"].default == "medium"
    assert '"effort": muehe if muehe in ("low", "medium", "high") else "medium"' in inspect.getsource(arbeitskopf.arbeite)
