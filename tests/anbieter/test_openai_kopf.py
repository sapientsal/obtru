from types import SimpleNamespace

from server.anbieter import openai_kopf
from tests.anbieter.hilfe import sammle


class Kunde:
    def __init__(self):
        self.aufruf = {}
        self.responses = self

    async def create(self, **werte):
        self.aufruf = werte

        async def strom():
            yield SimpleNamespace(type="response.created")
            yield SimpleNamespace(type="response.output_text.delta", delta="Guten ")
            yield SimpleNamespace(type="response.output_text.delta", delta="Morgen.")

        return strom()


async def test_antwort_kommt_stueckweise(monkeypatch):
    kunde = Kunde()
    monkeypatch.setattr(openai_kopf, "kunde", lambda: kunde)
    monkeypatch.delenv("OPENAI_MODELL", raising=False)
    antwort = await sammle(openai_kopf.OpenAIDenker().antworte("Sei kurz.", [{"role": "user", "content": "Hallo"}]))
    assert antwort == ["Guten ", "Morgen."]
    assert kunde.aufruf["model"] == openai_kopf.STANDARD_MODELL
    assert kunde.aufruf["reasoning"] == {"effort": "none"}
    assert kunde.aufruf["instructions"] == "Sei kurz."


def test_modell_laesst_sich_in_coolify_aendern(monkeypatch):
    monkeypatch.setenv("OPENAI_MODELL", "anderes-modell")
    assert openai_kopf.modell() == "anderes-modell"


async def test_waermen(monkeypatch):
    aufrufe = []

    class Modelle:
        async def retrieve(self, name):
            aufrufe.append(name)

    kunde = Kunde()
    kunde.models = Modelle()
    monkeypatch.setattr(openai_kopf, "kunde", lambda: kunde)
    monkeypatch.delenv("OPENAI_MODELL", raising=False)
    await openai_kopf.OpenAIDenker().waerme()
    assert aufrufe == [openai_kopf.STANDARD_MODELL]
