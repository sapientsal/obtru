"""Mitschreiben mit Deepgram Nova-3: Sprache zu Text, mit Unterscheidung der Stimmen.

Anders als der Zuhörer im Gespräch erkennt der Mitschreiber kein Satzende
für eine Antwort. Er schreibt mit und sagt zu jedem Stück, welche Stimme
gesprochen hat (Stimme 0, 1, 2 …). Namen kennt er nicht.
"""

import io
import json
import os
import wave
from collections.abc import AsyncIterator
from dataclasses import dataclass
from urllib.parse import urlencode

import httpx
from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosed

from server.anbieter.form import ABTASTRATE_MIKROFON, AnbieterFehler

ADRESSE = "wss://api.deepgram.com/v1/listen"
ADRESSE_GANZ = "https://api.deepgram.com/v1/listen"
MODELL = "nova-3"


@dataclass(frozen=True)
class Mitschriftstueck:
    stimme: int
    text: str
    fertig: bool      # False: Zwischenstand, kann sich noch ändern


def adresse(abtastrate: int = ABTASTRATE_MIKROFON, sprache: str = "de") -> str:
    werte = {"model": MODELL, "language": sprache, "encoding": "linear16", "sample_rate": abtastrate, "channels": 1,
             "diarize": "true", "punctuate": "true", "smart_format": "true", "interim_results": "true"}
    return f"{ADRESSE}?{urlencode(werte)}"


def _nach_stimmen(woerter: list[dict], fertig: bool) -> list[Mitschriftstueck]:
    stuecke: list[tuple[int, list[str]]] = []
    for wort in woerter:
        stimme = int(wort.get("speaker") or 0)
        text = wort.get("punctuated_word") or wort.get("word") or ""
        if not text:
            continue
        if stuecke and stuecke[-1][0] == stimme:
            stuecke[-1][1].append(text)
        else:
            stuecke.append((stimme, [text]))
    return [Mitschriftstueck(stimme, " ".join(teile), fertig) for stimme, teile in stuecke]


def deute(nachricht: dict) -> list[Mitschriftstueck]:
    """Übersetzt eine Nachricht von Deepgram in Stücke, je Stimme eines, in der gesprochenen Reihenfolge."""
    if nachricht.get("type") in ("Error", "FatalError"):
        raise AnbieterFehler(f"Deepgram: {nachricht.get('description') or nachricht.get('code') or 'Fehler'}")
    if nachricht.get("type") != "Results":
        return []
    auswahl = (nachricht.get("channel") or {}).get("alternatives") or [{}]
    return _nach_stimmen(auswahl[0].get("words") or [], bool(nachricht.get("is_final")))


def als_wav(ton: bytes, abtastrate: int) -> bytes:
    """Verpackt rohe 16-Bit-Werte (ein Kanal) als WAV-Datei."""
    ziel = io.BytesIO()
    with wave.open(ziel, "wb") as datei:
        datei.setnchannels(1)
        datei.setsampwidth(2)
        datei.setframerate(abtastrate)
        datei.writeframes(ton)
    return ziel.getvalue()


def deute_ganzes(antwort: dict) -> list[Mitschriftstueck]:
    """Übersetzt die Antwort auf eine ganze Aufnahme."""
    kanaele = (antwort.get("results") or {}).get("channels") or [{}]
    auswahl = kanaele[0].get("alternatives") or [{}]
    return _nach_stimmen(auswahl[0].get("words") or [], True)


def deute_getrennt(antwort: dict) -> list[Mitschriftstueck]:
    """Eine Aufnahme mit getrennten Kanälen: Kanal 1 ist Stimme 0 (das eigene Mikrofon), die Stimmen der anderen Kanäle
    folgen danach. Die Wörter aller Kanäle werden nach ihrer Zeit geordnet."""
    woerter, versatz = [], 0
    for nummer, kanal in enumerate((antwort.get("results") or {}).get("channels") or []):
        eigene = ((kanal.get("alternatives") or [{}])[0]).get("words") or []
        for wort in eigene:
            woerter.append({**wort, "speaker": 0 if nummer == 0 else versatz + int(wort.get("speaker") or 0)})
        versatz += 1 if nummer == 0 else 1 + max((int(w.get("speaker") or 0) for w in eigene), default=0)
    return _nach_stimmen(sorted(woerter, key=lambda w: float(w.get("start") or 0)), True)


async def _aus_datei(pfad: str, stueck: int = 1 << 20):
    with open(pfad, "rb") as datei:
        while teil := datei.read(stueck):
            yield teil


async def schreibe_ganzes(ton: bytes, abtastrate: int = ABTASTRATE_MIKROFON, sprache: str = "de") -> list[Mitschriftstueck]:
    """Schreibt eine fertige Aufnahme am Stück mit. Langsamer als live, trennt die Stimmen aber mit mehr Überblick."""
    return await _schicke_ganzes(als_wav(ton, abtastrate), sprache)


async def schreibe_datei(pfad: str, sprache: str = "de", getrennt: bool = False) -> list[Mitschriftstueck]:
    """Wie schreibe_ganzes, aber aus einer WAV-Datei. Sie wird stückweise hochgeladen, nicht ganz in den Speicher geholt.
    getrennt: Die Datei hat je Seite einen eigenen Kanal (Kanal 1 das eigene Mikrofon); Stimme 0 ist dann sicher die eigene."""
    # Mit fester Längenangabe, damit der Anbieter die Aufnahme als Ganzes behandelt und nicht als laufenden Strom.
    return await _schicke_ganzes(_aus_datei(pfad), sprache, os.path.getsize(pfad), getrennt)


async def _schicke_ganzes(inhalt, sprache: str, laenge: int | None = None, getrennt: bool = False) -> list[Mitschriftstueck]:
    schluessel = os.environ.get("DEEPGRAM_API_KEY", "")
    if not schluessel:
        raise AnbieterFehler("DEEPGRAM_API_KEY fehlt")
    werte = {"model": MODELL, "language": sprache, "diarize": "true", "punctuate": "true", "smart_format": "true"}
    if getrennt:
        werte["multichannel"] = "true"
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(600.0, connect=10.0)) as kunde:
            kopf = {"Authorization": f"Token {schluessel}", "Content-Type": "audio/wav"}
            if laenge is not None:
                kopf["Content-Length"] = str(laenge)
            antwort = await kunde.post(ADRESSE_GANZ, params=werte, content=inhalt, headers=kopf)
    except httpx.HTTPError as fehler:
        raise AnbieterFehler(f"Deepgram nicht erreichbar: {fehler}") from fehler
    if antwort.status_code >= 400:
        raise AnbieterFehler(f"Deepgram {antwort.status_code}: {antwort.text[:300]}")
    return deute_getrennt(antwort.json()) if getrennt else deute_ganzes(antwort.json())


class DeepgramMitschreiber:
    modell = MODELL

    def __init__(self, abtastrate: int = ABTASTRATE_MIKROFON):
        self.abtastrate = abtastrate
        self._leitung = None

    async def verbinde(self) -> None:
        schluessel = os.environ.get("DEEPGRAM_API_KEY", "")
        if not schluessel:
            raise AnbieterFehler("DEEPGRAM_API_KEY fehlt")
        try:
            self._leitung = await connect(adresse(self.abtastrate), additional_headers={"Authorization": f"Token {schluessel}"},
                                          open_timeout=10)
        except Exception as fehler:
            raise AnbieterFehler(f"Deepgram nicht erreichbar: {fehler}") from fehler

    async def _schicke(self, daten: bytes | str) -> None:
        if self._leitung is not None:
            try:
                await self._leitung.send(daten)
            except ConnectionClosed:
                pass

    async def sende(self, ton: bytes) -> None:
        await self._schicke(ton)

    async def halte_offen(self) -> None:
        """Während einer Pause ohne Ton: verhindert, dass Deepgram die Verbindung schließt."""
        await self._schicke(json.dumps({"type": "KeepAlive"}))

    async def beende(self) -> None:
        """Kein Ton mehr. Deepgram liefert den Rest und schließt dann von sich aus; stuecke() endet danach."""
        await self._schicke(json.dumps({"type": "CloseStream"}))

    async def stuecke(self) -> AsyncIterator[Mitschriftstueck]:
        try:
            async for roh in self._leitung:
                if isinstance(roh, bytes):
                    continue
                for stueck in deute(json.loads(roh)):
                    yield stueck
        except ConnectionClosed:
            return

    async def schliesse(self) -> None:
        if self._leitung is not None:
            try:
                await self._leitung.close()
            except Exception:
                pass
            self._leitung = None
