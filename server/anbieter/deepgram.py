"""Zuhören mit Deepgram Flux: Sprache zu Text mit Erkennung des Satzendes."""

import json
import os
from collections.abc import AsyncIterator
from urllib.parse import urlencode

from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosed

from server.anbieter.form import (
    ABTASTRATE_MIKROFON, BEGINN, ENDE, FAST_ENDE, WEITER, ZWISCHEN, AnbieterFehler, Zuhoerereignis,
)

ADRESSE = "wss://api.deepgram.com/v2/listen"
MODELL = "flux-general-multi"
ARTEN = {"StartOfTurn": BEGINN, "Update": ZWISCHEN, "EagerEndOfTurn": FAST_ENDE,
         "TurnResumed": WEITER, "EndOfTurn": ENDE}


def adresse(voreilig: bool, sprache: str = "de") -> str:
    werte = {"model": MODELL, "encoding": "linear16", "sample_rate": ABTASTRATE_MIKROFON,
             "language_hint": sprache}
    if voreilig:
        werte["eager_eot_threshold"] = 0.5
    return f"{ADRESSE}?{urlencode(werte)}"


def deute(nachricht: dict) -> Zuhoerereignis | None:
    """Übersetzt eine Nachricht von Deepgram in unsere Form."""
    if nachricht.get("type") in ("Error", "FatalError"):
        raise AnbieterFehler(f"Deepgram: {nachricht.get('description') or nachricht.get('code') or 'Fehler'}")
    if nachricht.get("type") != "TurnInfo":
        return None
    art = ARTEN.get(nachricht.get("event", ""))
    return Zuhoerereignis(art, nachricht.get("transcript", "")) if art else None


class DeepgramZuhoerer:
    def __init__(self, voreilig: bool = True):
        self.voreilig = voreilig
        self._leitung = None

    async def verbinde(self) -> None:
        schluessel = os.environ.get("DEEPGRAM_API_KEY", "")
        if not schluessel:
            raise AnbieterFehler("DEEPGRAM_API_KEY fehlt")
        try:
            self._leitung = await connect(
                adresse(self.voreilig), additional_headers={"Authorization": f"Token {schluessel}"},
                open_timeout=10,
            )
        except Exception as fehler:
            raise AnbieterFehler(f"Deepgram nicht erreichbar: {fehler}") from fehler

    async def sende(self, ton: bytes) -> None:
        if self._leitung is not None:
            try:
                await self._leitung.send(ton)
            except ConnectionClosed:
                pass

    async def ereignisse(self) -> AsyncIterator[Zuhoerereignis]:
        try:
            async for roh in self._leitung:
                if isinstance(roh, bytes):
                    continue
                ereignis = deute(json.loads(roh))
                if ereignis:
                    yield ereignis
        except ConnectionClosed:
            return

    async def schliesse(self) -> None:
        if self._leitung is not None:
            try:
                await self._leitung.send(json.dumps({"type": "CloseStream"}))
                await self._leitung.close()
            except Exception:
                pass
            self._leitung = None
