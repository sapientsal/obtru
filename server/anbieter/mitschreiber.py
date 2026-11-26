"""Mitschreiben mit Deepgram Nova-3: Sprache zu Text, mit Unterscheidung der Stimmen.

Anders als der Zuhörer im Gespräch erkennt der Mitschreiber kein Satzende
für eine Antwort. Er schreibt mit und sagt zu jedem Stück, welche Stimme
gesprochen hat (Stimme 0, 1, 2 …). Namen kennt er nicht.
"""

import json
import os
from collections.abc import AsyncIterator
from dataclasses import dataclass
from urllib.parse import urlencode

from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosed

from server.anbieter.form import ABTASTRATE_MIKROFON, AnbieterFehler

ADRESSE = "wss://api.deepgram.com/v1/listen"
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


def deute(nachricht: dict) -> list[Mitschriftstueck]:
    """Übersetzt eine Nachricht von Deepgram in Stücke, je Stimme eines, in der gesprochenen Reihenfolge."""
    if nachricht.get("type") in ("Error", "FatalError"):
        raise AnbieterFehler(f"Deepgram: {nachricht.get('description') or nachricht.get('code') or 'Fehler'}")
    if nachricht.get("type") != "Results":
        return []
    auswahl = (nachricht.get("channel") or {}).get("alternatives") or [{}]
    fertig = bool(nachricht.get("is_final"))
    stuecke: list[tuple[int, list[str]]] = []
    for wort in auswahl[0].get("words") or []:
        stimme = int(wort.get("speaker") or 0)
        text = wort.get("punctuated_word") or wort.get("word") or ""
        if not text:
            continue
        if stuecke and stuecke[-1][0] == stimme:
            stuecke[-1][1].append(text)
        else:
            stuecke.append((stimme, [text]))
    return [Mitschriftstueck(stimme, " ".join(woerter), fertig) for stimme, woerter in stuecke]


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
