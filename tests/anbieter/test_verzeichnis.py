import pytest

from server.anbieter import elevenlabs, verzeichnis
from server.anbieter.form import AnbieterFehler

ALLE = ("DEEPGRAM_API_KEY", "ELEVENLABS_API_KEY", "ANTHROPIC_API_KEY", "OPENAI_API_KEY", "ELEVENLABS_STIMME")


@pytest.fixture(autouse=True)
def ohne_schluessel(monkeypatch):
    for name in ALLE:
        monkeypatch.delenv(name, raising=False)


def test_uebersicht_zeigt_nur_ob_schluessel_da_sind(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sehr-geheim")
    uebersicht = verzeichnis.uebersicht()
    assert uebersicht["koepfe"] == [{"name": "claude", "bereit": True}, {"name": "openai", "bereit": False}]
    assert uebersicht["zuhoeren"]["bereit"] is False
    assert "sehr-geheim" not in str(uebersicht)


def test_kopf_ohne_schluessel_oder_unbekannt(monkeypatch):
    with pytest.raises(AnbieterFehler, match="ANTHROPIC_API_KEY"):
        verzeichnis.baue_denker("claude")
    with pytest.raises(AnbieterFehler, match="Unbekannter"):
        verzeichnis.baue_denker("irgendwer")
    monkeypatch.setenv("OPENAI_API_KEY", "x")
    assert verzeichnis.baue_denker("openai").name == "openai"


async def test_sprecher_nimmt_gewaehlte_oder_erste_stimme(monkeypatch):
    abfragen = []

    async def stimmen():
        abfragen.append(1)
        return [{"id": "erste", "name": "A", "sprache": "de"}]

    monkeypatch.setattr(elevenlabs, "stimmen", stimmen)
    monkeypatch.setattr(verzeichnis, "_erste_stimme", None)
    assert (await verzeichnis.baue_sprecher("meine", None)).stimme == "meine"
    assert (await verzeichnis.baue_sprecher("meine", None)).name == "elevenlabs-laufend"
    assert (await verzeichnis.baue_sprecher("meine", None, laufend=False)).name == "elevenlabs-satzweise"
    assert (await verzeichnis.baue_sprecher(None, "eleven_v4_turbo")).stimme == "erste"
    assert (await verzeichnis.baue_sprecher(None, None)).stimme == "erste"
    assert len(abfragen) == 1              # nur einmal nachgeschlagen
    monkeypatch.setenv("ELEVENLABS_STIMME", "aus-coolify")
    assert (await verzeichnis.baue_sprecher(None, None)).stimme == "aus-coolify"


def test_zuhoerer():
    assert verzeichnis.baue_zuhoerer(voreilig=False).voreilig is False
    assert verzeichnis.baue_zuhoerer(True, 0.6, 0.35).schwelle_frueh == 0.35


def test_sprechen_und_wieder_abhoeren(monkeypatch):
    import asyncio

    from server.anbieter import elevenlabs, verzeichnis
    from server.anbieter.mitschreiber import Mitschriftstueck

    async def satz(self, text):
        assert (self.stimme, text) == ("stimme-1", "Bi Wai Di")
        yield b"\x00\x01" * 10

    async def schreibe_ganzes(ton, abtastrate):
        assert abtastrate == elevenlabs.ABTASTRATE and ton
        return [Mitschriftstueck(0, "BYD", True), Mitschriftstueck(0, "Seal", True)]

    monkeypatch.setattr(elevenlabs.ElevenLabsSatzSprecher, "_satz", satz)
    monkeypatch.setattr(verzeichnis, "schreibe_ganzes", schreibe_ganzes)
    assert asyncio.run(verzeichnis.sprich_und_hoere("Bi Wai Di", stimme="stimme-1")) == "BYD Seal"
