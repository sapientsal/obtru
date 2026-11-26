import httpx
import pytest

from server.anbieter import elevenlabs
from server.anbieter.form import AnbieterFehler
from tests.anbieter.hilfe import sammle


def test_ton_wird_nur_in_ganzen_paaren_weitergegeben():
    paare = elevenlabs.Paarbilder()
    assert paare.nimm(b"\x01\x02\x03") == b"\x01\x02"
    assert paare.nimm(b"\x04") == b"\x03\x04"
    assert paare.nimm(b"") == b""


@pytest.fixture
def anbieter(monkeypatch):
    gesehen = {}

    def antworte(anfrage: httpx.Request) -> httpx.Response:
        gesehen["pfad"] = anfrage.url.path
        gesehen["format"] = anfrage.url.params.get("output_format")
        gesehen["schluessel"] = anfrage.headers.get("xi-api-key")
        if anfrage.url.path == "/v1/voices":
            return httpx.Response(200, json={"voices": [{"voice_id": "v1", "name": "Anna", "labels": {"language": "de"}}]})
        if "kaputt" in anfrage.url.path:
            return httpx.Response(401, json={"detail": "falscher Schlüssel"})
        gesehen["inhalt"] = anfrage.content
        return httpx.Response(200, content=b"\x01\x02\x03\x04")

    kunde = httpx.AsyncClient(base_url=elevenlabs.BASIS, transport=httpx.MockTransport(antworte))
    monkeypatch.setattr(elevenlabs, "kunde", lambda: kunde)
    monkeypatch.setenv("ELEVENLABS_API_KEY", "geheim")
    return gesehen


async def test_sprechen_schickt_text_und_liefert_ton(anbieter):
    ton = b"".join(await sammle(elevenlabs.ElevenLabsSprecher("v1").sprich("Hallo")))
    assert ton == b"\x01\x02\x03\x04"
    assert anbieter["pfad"] == "/v1/text-to-speech/v1/stream"
    assert anbieter["format"] == "pcm_24000"
    assert anbieter["schluessel"] == "geheim"
    assert b'"eleven_flash_v2_5"' in anbieter["inhalt"] and b'"de"' in anbieter["inhalt"]


async def test_fehler_vom_anbieter_wird_gemeldet(anbieter):
    with pytest.raises(AnbieterFehler, match="401"):
        await sammle(elevenlabs.ElevenLabsSprecher("kaputt").sprich("Hallo"))


async def test_stimmen_liste(anbieter):
    assert await elevenlabs.stimmen() == [{"id": "v1", "name": "Anna", "sprache": "de"}]


def test_unbekanntes_modell_und_fehlender_schluessel(monkeypatch):
    with pytest.raises(AnbieterFehler):
        elevenlabs.ElevenLabsSprecher("v1", "gibt_es_nicht")
    monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)
    with pytest.raises(AnbieterFehler, match="ELEVENLABS_API_KEY"):
        elevenlabs.kopf()
