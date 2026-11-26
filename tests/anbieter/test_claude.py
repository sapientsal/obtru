from contextlib import asynccontextmanager

from server.anbieter import claude
from tests.anbieter.hilfe import sammle


class Strom:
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
