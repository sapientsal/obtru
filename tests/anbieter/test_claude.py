from contextlib import asynccontextmanager

from server.anbieter import claude
from tests.anbieter.hilfe import sammle


class Verbrauch:
    input_tokens, output_tokens = 900, 12
    cache_read_input_tokens, cache_creation_input_tokens = 300, 0


class Strom:
    @property
    def current_message_snapshot(self):
        from types import SimpleNamespace

        return SimpleNamespace(usage=Verbrauch())

    @property
    async def text_stream(self):
        for stueck in ("Guten ", "Morgen."):
            yield stueck


class Kunde:
    def __init__(self):
        self.aufruf = {}
        self.messages = self

    @asynccontextmanager
    async def stream(self, **werte):
        self.aufruf = werte
        yield Strom()


async def test_antwort_kommt_stueckweise_ohne_nachdenk_modus(monkeypatch):
    kunde = Kunde()
    monkeypatch.setattr(claude, "kunde", lambda: kunde)
    verlauf = [{"role": "user", "content": "Hallo"}]
    assert await sammle(claude.ClaudeDenker().antworte("Sei kurz.", verlauf)) == ["Guten ", "Morgen."]
    assert kunde.aufruf["model"] == "claude-haiku-5-5"
    assert kunde.aufruf["thinking"] == {"type": "disabled"}
    assert kunde.aufruf["output_config"] == {"effort": "low"}
    assert kunde.aufruf["system"][0]["text"] == "Sei kurz."
    assert kunde.aufruf["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert kunde.aufruf["messages"] == verlauf


async def test_verbrauch_wird_vom_anbieter_uebernommen(monkeypatch):
    monkeypatch.setattr(claude, "kunde", lambda: Kunde())
    zaehler = {}
    await sammle(claude.ClaudeDenker().antworte("Sei kurz.", [{"role": "user", "content": "Hallo"}], zaehler))
    assert zaehler == {"modell": "claude-haiku-5-5", "geschaetzt": False, "eingabe": 900, "ausgabe": 12,
                       "cache_gelesen": 300, "cache_geschrieben": 0}


def test_ohne_zahlen_des_anbieters_bleibt_die_schaetzung():
    zaehler = {"geschaetzt": True, "eingabe": 7}
    claude.merke_verbrauch(None, zaehler)
    assert zaehler == {"geschaetzt": True, "eingabe": 7}


async def test_waermen_haelt_die_verbindung_offen(monkeypatch):
    aufrufe = []

    class Modelle:
        async def list(self, **werte):
            aufrufe.append(werte)

    kunde = Kunde()
    kunde.models = Modelle()
    monkeypatch.setattr(claude, "kunde", lambda: kunde)
    await claude.ClaudeDenker().waerme()
    assert aufrufe == [{"limit": 1}]


def test_verbindung_bleibt_zwei_minuten_offen(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    monkeypatch.setattr(claude, "_kunde", None)
    pool = claude.kunde()._client._transport._pool
    assert pool._keepalive_expiry == 120.0


def test_anweisung_in_zwei_teilen_zum_zwischenspeichern():
    """Analyse vom 03.12.2026: Ändert sich nur das Wissen, bleibt der feste Teil beim Anbieter gespeichert."""
    from server.anbieter import claude

    eins = claude.bloecke("Nur ein Stück")
    assert eins == [{"type": "text", "text": "Nur ein Stück", "cache_control": {"type": "ephemeral"}}]
    zwei = claude.bloecke(f"Regeln\n\n{claude.TRENNER}\n\nGedächtnis:\n- per Du")
    assert [b["text"] for b in zwei] == ["Regeln", f"{claude.TRENNER}\n\nGedächtnis:\n- per Du"] and all(b["cache_control"] == {"type": "ephemeral"} for b in zwei)
    assert "".join(b["text"] for b in zwei).replace("Regeln", "Regeln\n\n") == f"Regeln\n\n{claude.TRENNER}\n\nGedächtnis:\n- per Du"

    from server.sprache.anweisung import TRENNER
    assert claude.TRENNER in TRENNER                                   # beide Seiten meinen dieselbe Trennzeile
