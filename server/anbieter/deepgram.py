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


SCHLUESSELWOERTER_HOECHSTENS = 80     # Deepgram erlaubt zusammen höchstens 500 Token; 80 kurze Begriffe bleiben darunter
SCHWELLE_ENDE = (0.5, 0.9, 0.7)    # kleinster, größter, üblicher Wert
SCHWELLE_FRUEH = (0.3, 0.9, 0.4)


def begrenze(wert: float | None, grenzen: tuple[float, float, float]) -> float:
    unten, oben, ueblich = grenzen
    try:
        return round(min(oben, max(unten, float(wert))), 2)
    except (TypeError, ValueError):
        return ueblich


def adresse(voreilig: bool, schwelle_ende: float | None = None, schwelle_frueh: float | None = None,
            sprache: str = "de", schluesselwoerter: list[str] | None = None) -> str:
    """schwelle_ende: wie sicher das Satzende sein muss. schwelle_frueh: ab wann vorbereitet wird.
    schluesselwoerter: Namen und Begriffe, die Deepgram besonders gut erkennen soll (BYD, 2trde, Händlernamen …)."""
    ende = begrenze(schwelle_ende, SCHWELLE_ENDE)
    werte = {"model": MODELL, "encoding": "linear16", "sample_rate": ABTASTRATE_MIKROFON,
             "language_hint": sprache, "eot_threshold": ende}
    if voreilig:
        werte["eager_eot_threshold"] = min(begrenze(schwelle_frueh, SCHWELLE_FRUEH), ende)
    begriffe = list(dict.fromkeys(w.strip()[:40] for w in schluesselwoerter or [] if w and w.strip()))[:SCHLUESSELWOERTER_HOECHSTENS]
    return f"{ADRESSE}?{urlencode(werte)}" + ("&" + urlencode([("keyterm", w) for w in begriffe]) if begriffe else "")


def deute(nachricht: dict) -> Zuhoerereignis | None:
    """Übersetzt eine Nachricht von Deepgram in unsere Form."""
    if nachricht.get("type") in ("Error", "FatalError"):
        raise AnbieterFehler(f"Deepgram: {nachricht.get('description') or nachricht.get('code') or 'Fehler'}")
    if nachricht.get("type") != "TurnInfo":
        return None
    art = ARTEN.get(nachricht.get("event", ""))
    return Zuhoerereignis(art, nachricht.get("transcript", "")) if art else None


class DeepgramZuhoerer:
    modell = MODELL

    def __init__(self, voreilig: bool = True, schwelle_ende: float | None = None,
                 schwelle_frueh: float | None = None, schluesselwoerter: list[str] | None = None):
        self.voreilig, self.schwelle_ende, self.schwelle_frueh = voreilig, schwelle_ende, schwelle_frueh
        self.schluesselwoerter = schluesselwoerter or []
        self._leitung = None

    async def verbinde(self) -> None:
        schluessel = os.environ.get("DEEPGRAM_API_KEY", "")
        if not schluessel:
            raise AnbieterFehler("DEEPGRAM_API_KEY fehlt")
        try:
            self._leitung = await connect(
                adresse(self.voreilig, self.schwelle_ende, self.schwelle_frueh, schluesselwoerter=self.schluesselwoerter),
                additional_headers={"Authorization": f"Token {schluessel}"},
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
