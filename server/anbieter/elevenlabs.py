"""Sprechen mit ElevenLabs. Der Ton kommt stückweise, sobald er entsteht."""

import os
from collections.abc import AsyncIterator

import httpx

from server.anbieter.form import AnbieterFehler

BASIS = "https://api.elevenlabs.io"
ABTASTRATE = 24000
MODELLE = ("eleven_flash_v2_5", "eleven_v4_turbo")
_kunde: httpx.AsyncClient | None = None


def kunde() -> httpx.AsyncClient:
    """Dauerhafte Verbindung, damit nicht jeder Satz neu verbinden muss."""
    global _kunde
    if _kunde is None:
        _kunde = httpx.AsyncClient(base_url=BASIS, timeout=httpx.Timeout(20.0, connect=5.0))
    return _kunde


def kopf() -> dict[str, str]:
    schluessel = os.environ.get("ELEVENLABS_API_KEY", "")
    if not schluessel:
        raise AnbieterFehler("ELEVENLABS_API_KEY fehlt")
    return {"xi-api-key": schluessel}


class Paarbilder:
    """Ton besteht aus Paaren von Bytes. Gibt nur vollständige Paare weiter."""

    def __init__(self) -> None:
        self._rest = b""

    def nimm(self, stueck: bytes) -> bytes:
        daten = self._rest + stueck
        gerade = len(daten) - (len(daten) % 2)
        self._rest = daten[gerade:]
        return daten[:gerade]


async def stimmen() -> list[dict]:
    """Die Stimmen, die im Konto zur Auswahl stehen."""
    try:
        antwort = await kunde().get("/v1/voices", headers=kopf())
        antwort.raise_for_status()
    except httpx.HTTPError as fehler:
        raise AnbieterFehler(f"ElevenLabs: {fehler}") from fehler
    return [
        {"id": stimme["voice_id"], "name": stimme.get("name", ""),
         "sprache": (stimme.get("labels") or {}).get("language", "")}
        for stimme in antwort.json().get("voices", [])
    ]


class ElevenLabsSprecher:
    name = "elevenlabs"
    abtastrate = ABTASTRATE

    def __init__(self, stimme: str, modell: str = MODELLE[0]):
        if modell not in MODELLE:
            raise AnbieterFehler(f"Unbekanntes Stimmenmodell: {modell}")
        self.stimme = stimme
        self.modell = modell

    async def sprich(self, text: str) -> AsyncIterator[bytes]:
        paare = Paarbilder()
        try:
            async with kunde().stream(
                "POST", f"/v1/text-to-speech/{self.stimme}/stream",
                params={"output_format": f"pcm_{ABTASTRATE}"}, headers=kopf(),
                json={"text": text, "model_id": self.modell, "language_code": "de"},
            ) as antwort:
                if antwort.status_code >= 400:
                    inhalt = (await antwort.aread()).decode(errors="replace")[:300]
                    raise AnbieterFehler(f"ElevenLabs {antwort.status_code}: {inhalt}")
                async for stueck in antwort.aiter_bytes():
                    ton = paare.nimm(stueck)
                    if ton:
                        yield ton
        except httpx.HTTPError as fehler:
            raise AnbieterFehler(f"ElevenLabs: {fehler}") from fehler
