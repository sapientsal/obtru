"""Sprechen mit ElevenLabs. Der Ton kommt stückweise, sobald er entsteht."""

import asyncio
import base64
import json
import os
from collections.abc import AsyncIterator
from contextlib import aclosing
from urllib.parse import urlencode

import httpx
from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosed

from server.anbieter.form import AnbieterFehler
from server.anbieter.saetze import SATZENDE, in_saetze

BASIS = "https://api.elevenlabs.io"
BASIS_LAUFEND = "wss://api.elevenlabs.io"
# Ab wie vielen Zeichen Ton erzeugt wird. Klein heißt früher Ton, groß heißt bessere Betonung.
ZEICHEN_BIS_TON = [50, 90, 120, 160]
ABTASTRATE = 24000
MODELLE = ("eleven_flash_v2_5", "eleven_v4_turbo")
_kunde: httpx.AsyncClient | None = None


def kunde() -> httpx.AsyncClient:
    """Dauerhafte Verbindung, damit nicht jeder Satz neu verbinden muss."""
    global _kunde
    if _kunde is None:
        _kunde = httpx.AsyncClient(
            base_url=BASIS, timeout=httpx.Timeout(20.0, connect=5.0),
            limits=httpx.Limits(max_keepalive_connections=10, keepalive_expiry=120.0),
        )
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


async def bibliothek(sprache: str = "de", suche: str = "", seite: int = 0) -> dict:
    """Stimmen aus der öffentlichen Bibliothek, mit Hörprobe."""
    werte: dict = {"language": sprache, "page_size": 24, "page": seite}
    if suche.strip():
        werte["search"] = suche.strip()
    try:
        antwort = await kunde().get("/v1/shared-voices", params=werte, headers=kopf())
        antwort.raise_for_status()
    except httpx.HTTPError as fehler:
        raise AnbieterFehler(f"ElevenLabs: {fehler}") from fehler
    daten = antwort.json()
    return {
        "mehr": bool(daten.get("has_more")),
        "stimmen": [
            {"id": s["voice_id"], "besitzer": s["public_owner_id"], "name": s.get("name", ""),
             "geschlecht": s.get("gender", ""), "alter": s.get("age", ""),
             "beschreibung": s.get("description") or s.get("descriptive") or "",
             "hoerprobe": s.get("preview_url"), "frei": bool(s.get("free_users_allowed")),
             "schon_da": bool(s.get("is_added_by_user"))}
            for s in daten.get("voices", [])
        ],
    }


async def uebernimm(besitzer: str, stimme: str, name: str) -> str:
    """Nimmt eine Stimme aus der Bibliothek ins eigene Konto. Gibt ihre Kennung zurück."""
    try:
        antwort = await kunde().post(f"/v1/voices/add/{besitzer}/{stimme}", headers=kopf(),
                                     json={"new_name": name[:60] or "Obtru"})
    except httpx.HTTPError as fehler:
        raise AnbieterFehler(f"ElevenLabs: {fehler}") from fehler
    if antwort.status_code >= 400:
        raise AnbieterFehler(f"ElevenLabs {antwort.status_code}: {antwort.text[:300]}")
    return antwort.json().get("voice_id", stimme)


class ElevenLabsSatzSprecher:
    """Satzweise: Jeder fertige Satz wird einzeln in Ton verwandelt."""

    name = "elevenlabs-satzweise"
    abtastrate = ABTASTRATE

    def __init__(self, stimme: str, modell: str = MODELLE[0]):
        if modell not in MODELLE:
            raise AnbieterFehler(f"Unbekanntes Stimmenmodell: {modell}")
        self.stimme = stimme
        self.modell = modell

    async def _satz(self, text: str) -> AsyncIterator[bytes]:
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

    async def sprich(self, stuecke: AsyncIterator[str], zaehler: dict | None = None) -> AsyncIterator[bytes]:
        zaehler = {} if zaehler is None else zaehler
        zaehler.update(modell=self.modell, zeichen=0)
        async with aclosing(in_saetze(stuecke)) as saetze:
            async for satz in saetze:
                zaehler["zeichen"] += len(satz)
                async with aclosing(self._satz(satz)) as toene:
                    async for ton in toene:
                        yield ton


def deute(nachricht: dict) -> tuple[bytes, bool, int]:
    """Übersetzt eine Nachricht der laufenden Verbindung in (Ton, fertig, Zeichen).

    Zeichen: wie viele Buchstaben des Textes in diesem Stück Ton gesprochen werden.
    """
    if nachricht.get("error") or nachricht.get("code"):
        raise AnbieterFehler(f"ElevenLabs: {nachricht.get('message') or nachricht.get('error')}")
    ton = base64.b64decode(nachricht["audio"]) if nachricht.get("audio") else b""
    zeichen = len((nachricht.get("alignment") or {}).get("chars") or [])
    return ton, bool(nachricht.get("isFinal")), zeichen


class ElevenLabsSprecher:
    """Laufend: Der Text geht an den Anbieter, während er entsteht.

    Der Ton beginnt, sobald der erste kurze Satz fertig ist oder genug Zeichen
    da sind. Die ganze Antwort ist ein Zusammenhang, das klingt natürlicher.
    """

    name = "elevenlabs-laufend"
    abtastrate = ABTASTRATE

    def __init__(self, stimme: str, modell: str = MODELLE[0]):
        if modell not in MODELLE:
            raise AnbieterFehler(f"Unbekanntes Stimmenmodell: {modell}")
        self.stimme = stimme
        self.modell = modell

    def adresse(self) -> str:
        werte = {"model_id": self.modell, "output_format": f"pcm_{ABTASTRATE}", "language_code": "de",
                 "sync_alignment": "true"}
        return f"{BASIS_LAUFEND}/v1/text-to-speech/{self.stimme}/stream-input?{urlencode(werte)}"

    async def _schreibe(self, leitung, stuecke: AsyncIterator[str], zaehler: dict) -> None:
        """Schickt den Text weiter. Nach dem ersten Satz wird sofort Ton verlangt."""
        try:
            await leitung.send(json.dumps({"text": " ", "generation_config": {"chunk_length_schedule": ZEICHEN_BIS_TON}}))
            bisher, erster_satz_raus = "", False
            async with aclosing(stuecke) as strom:
                async for stueck in strom:
                    if not stueck:
                        continue
                    bisher += stueck
                    zaehler["zeichen"] += len(stueck)
                    sofort = not erster_satz_raus and SATZENDE.search(bisher + " ") is not None
                    erster_satz_raus = erster_satz_raus or sofort
                    await leitung.send(json.dumps({"text": stueck, "flush": True} if sofort else {"text": stueck}))
            await leitung.send(json.dumps({"text": ""}))
        except ConnectionClosed:
            pass
        except BaseException:
            await leitung.close()
            raise

    async def sprich(self, stuecke: AsyncIterator[str], zaehler: dict | None = None) -> AsyncIterator[bytes]:
        zaehler = {} if zaehler is None else zaehler
        zaehler.update(modell=self.modell, zeichen=0)
        paare = Paarbilder()
        try:
            leitung = await connect(self.adresse(), additional_headers=kopf(), open_timeout=10, max_size=None)
        except AnbieterFehler:
            raise
        except Exception as fehler:
            raise AnbieterFehler(f"ElevenLabs nicht erreichbar: {fehler}") from fehler
        schreiber = asyncio.create_task(self._schreibe(leitung, stuecke, zaehler))
        try:
            async for roh in leitung:
                ton, fertig, zeichen = deute(json.loads(roh))
                ton = paare.nimm(ton)
                if ton:
                    # Vor dem Ton melden, bis zu welchem Buchstaben er reicht: Der Text läuft exakt mit.
                    # Ohne Zeitmarken bleibt der Wert leer, dann schätzt die Seite.
                    if zeichen:
                        zaehler["gesprochen"] = zaehler.get("gesprochen", 0) + zeichen
                    yield ton
                if fertig:
                    break
            if schreiber.done() and not schreiber.cancelled() and schreiber.exception():
                raise schreiber.exception()
        except ConnectionClosed as fehler:
            if schreiber.done() and not schreiber.cancelled() and schreiber.exception():
                raise schreiber.exception() from None
            if fehler.rcvd and fehler.rcvd.code not in (1000, 1001):
                raise AnbieterFehler(f"ElevenLabs: Verbindung beendet ({fehler.rcvd.code} {fehler.rcvd.reason})") from fehler
        finally:
            schreiber.cancel()
            await leitung.close()
