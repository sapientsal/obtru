import httpx
import pytest

from server.anbieter import elevenlabs
from server.anbieter.form import AnbieterFehler
from tests.anbieter.hilfe import sammle


async def text(*stuecke):
    for stueck in stuecke:
        yield stueck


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
        if anfrage.url.path == "/v1/shared-voices":
            gesehen["suche"] = dict(anfrage.url.params)
            return httpx.Response(200, json={"has_more": True, "voices": [{
                "voice_id": "b1", "public_owner_id": "p1", "name": "Lena", "gender": "female", "age": "young",
                "description": "Ruhig", "preview_url": "https://x/probe.mp3", "free_users_allowed": False}]})
        if anfrage.url.path == "/v1/voices/add/p1/b1":
            gesehen["inhalt"] = anfrage.content
            return httpx.Response(200, json={"voice_id": "neu1"})
        if anfrage.url.path.startswith("/v1/voices/add/"):
            return httpx.Response(402, json={"detail": "Tarif reicht nicht"})
        if "kaputt" in anfrage.url.path:
            return httpx.Response(401, json={"detail": "falscher Schlüssel"})
        gesehen["inhalt"] = anfrage.content
        return httpx.Response(200, content=b"\x01\x02\x03\x04")

    kunde = httpx.AsyncClient(base_url=elevenlabs.BASIS, transport=httpx.MockTransport(antworte))
    monkeypatch.setattr(elevenlabs, "kunde", lambda: kunde)
    monkeypatch.setenv("ELEVENLABS_API_KEY", "geheim")
    return gesehen


async def test_sprechen_schickt_text_und_liefert_ton(anbieter):
    ton = b"".join(await sammle(elevenlabs.ElevenLabsSatzSprecher("v1").sprich(text("Hal", "lo."))))
    assert ton == b"\x01\x02\x03\x04"
    assert anbieter["pfad"] == "/v1/text-to-speech/v1/stream"
    assert anbieter["format"] == "pcm_24000"
    assert anbieter["schluessel"] == "geheim"
    assert b'"eleven_flash_v2_5"' in anbieter["inhalt"] and b'"de"' in anbieter["inhalt"]


async def test_fehler_vom_anbieter_wird_gemeldet(anbieter):
    with pytest.raises(AnbieterFehler, match="401"):
        await sammle(elevenlabs.ElevenLabsSatzSprecher("kaputt").sprich(text("Hallo.")))


async def test_stimmen_liste(anbieter):
    assert await elevenlabs.stimmen() == [{"id": "v1", "name": "Anna", "sprache": "de"}]


def test_unbekanntes_modell_und_fehlender_schluessel(monkeypatch):
    with pytest.raises(AnbieterFehler):
        elevenlabs.ElevenLabsSprecher("v1", "gibt_es_nicht")
    monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)
    with pytest.raises(AnbieterFehler, match="ELEVENLABS_API_KEY"):
        elevenlabs.kopf()


async def test_bibliothek_durchsuchen_und_stimme_uebernehmen(anbieter):
    ergebnis = await elevenlabs.bibliothek("de", "ruhig")
    assert anbieter["suche"]["language"] == "de" and anbieter["suche"]["search"] == "ruhig"
    assert ergebnis["mehr"] is True
    assert ergebnis["stimmen"][0] == {
        "id": "b1", "besitzer": "p1", "name": "Lena", "geschlecht": "female", "alter": "young",
        "beschreibung": "Ruhig", "hoerprobe": "https://x/probe.mp3", "frei": False, "schon_da": False}
    assert await elevenlabs.uebernimm("p1", "b1", "Lena") == "neu1"
    assert b'"new_name":"Lena"' in anbieter["inhalt"].replace(b" ", b"")
    with pytest.raises(AnbieterFehler, match="402"):
        await elevenlabs.uebernimm("p9", "b9", "X")


def test_nachricht_der_laufenden_verbindung():
    import base64

    assert elevenlabs.deute({"audio": base64.b64encode(b"\x01\x02").decode()}) == (b"\x01\x02", False, 0)
    assert elevenlabs.deute({"audio": None, "isFinal": True}) == (b"", True, 0)
    mit_text = {"audio": base64.b64encode(b"\x01\x02").decode(), "alignment": {"chars": list("Klar.")}}
    assert elevenlabs.deute(mit_text) == (b"\x01\x02", False, 5)
    with pytest.raises(AnbieterFehler, match="Stimme unbekannt"):
        elevenlabs.deute({"error": "voice_not_found", "message": "Stimme unbekannt"})


class Leitung:
    """Nachgebaute laufende Verbindung: merkt sich Gesendetes, liefert zwei Stücke Ton."""

    def __init__(self):
        import asyncio

        self.gesendet, self.zu = [], False
        self.schlange = asyncio.Queue()

    async def send(self, roh):
        import base64
        import json

        nachricht = json.loads(roh)
        self.gesendet.append(nachricht)
        if nachricht.get("flush"):
            self.schlange.put_nowait(json.dumps({"audio": base64.b64encode(b"\x01\x02").decode(),
                                                 "alignment": {"chars": list("Klar. ")}}))
        if nachricht["text"] == "":
            self.schlange.put_nowait(json.dumps({"audio": base64.b64encode(b"\x03\x04").decode()}))
            self.schlange.put_nowait(json.dumps({"isFinal": True}))

    def __aiter__(self):
        return self

    async def __anext__(self):
        return await self.schlange.get()

    async def close(self):
        self.zu = True


async def test_laufend_schickt_text_stueckweise_und_verlangt_nach_dem_ersten_satz_sofort_ton(monkeypatch):
    leitung, gesehen = Leitung(), {}

    async def connect(adresse, **werte):
        gesehen["adresse"], gesehen["kopf"] = adresse, werte["additional_headers"]
        return leitung

    monkeypatch.setattr(elevenlabs, "connect", connect)
    monkeypatch.setenv("ELEVENLABS_API_KEY", "geheim")
    sprecher = elevenlabs.ElevenLabsSprecher("v1", "eleven_v4_turbo")
    zaehler = {}
    ton = await sammle(sprecher.sprich(text("Klar", ". ", "Dein Termin ", "ist um zwei."), zaehler))
    assert zaehler == {"modell": "eleven_v4_turbo", "zeichen": 30, "gesprochen": 6}
    assert "sync_alignment=true" in gesehen["adresse"]
    assert ton == [b"\x01\x02", b"\x03\x04"]
    assert gesehen["adresse"].startswith("wss://api.elevenlabs.io/v1/text-to-speech/v1/stream-input?")
    assert "model_id=eleven_v4_turbo" in gesehen["adresse"] and "output_format=pcm_24000" in gesehen["adresse"]
    assert gesehen["kopf"] == {"xi-api-key": "geheim"}
    assert leitung.gesendet[0]["generation_config"]["chunk_length_schedule"][0] == 50
    assert [n.get("flush", False) for n in leitung.gesendet[1:]] == [False, True, False, False, False]
    assert leitung.gesendet[-1] == {"text": ""}
    assert leitung.zu
