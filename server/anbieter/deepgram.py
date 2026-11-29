"""Zuhören mit Deepgram Flux: Sprache zu Text mit Erkennung des Satzendes."""

import json
import logging
import os
import re
from collections.abc import AsyncIterator
from urllib.parse import urlencode

from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosed, InvalidStatus

from server.anbieter.form import (
    ABTASTRATE_MIKROFON, BEGINN, ENDE, FAST_ENDE, WEITER, ZWISCHEN, AnbieterFehler, Zuhoerereignis,
)

ADRESSE = "wss://api.deepgram.com/v2/listen"
MODELL = "flux-general-multi"
ARTEN = {"StartOfTurn": BEGINN, "Update": ZWISCHEN, "EagerEndOfTurn": FAST_ENDE,
         "TurnResumed": WEITER, "EndOfTurn": ENDE}


SCHLUESSELWOERTER_HOECHSTENS = 60     # Deepgram erlaubt zusammen höchstens 500 Token
ZEICHEN_HOECHSTENS = 600              # zusammen; deutsche Namen brauchen mehr Token je Zeichen, das bleibt sicher darunter
ZEICHEN_JE_BEGRIFF = 30
RECHTSFORM = re.compile(r"\s*(?:,\s*)?\b(?:gmbh|mbh|ag|kg|ohg|ug|e\.?\s?k\.?|co\.?|haftungsbeschränkt)(?=\W|$)\.?", re.IGNORECASE)
log = logging.getLogger(__name__)
SCHWELLE_ENDE = (0.5, 0.9, 0.7)    # kleinster, größter, üblicher Wert
SCHWELLE_FRUEH = (0.3, 0.9, 0.4)


def begrenze(wert: float | None, grenzen: tuple[float, float, float]) -> float:
    unten, oben, ueblich = grenzen
    try:
        return round(min(oben, max(unten, float(wert))), 2)
    except (TypeError, ValueError):
        return ueblich


def begriffe_fuer_deepgram(schluesselwoerter: list[str] | None) -> list[str]:
    """Kurz und innerhalb des Budgets: ohne Rechtsform (die sagt niemand), je Begriff höchstens 30 Zeichen, zusammen höchstens 600."""
    ergebnis, summe = [], 0
    for wort in schluesselwoerter or []:
        kurz = " ".join(RECHTSFORM.sub(" ", (wort or "").replace("&", " ")).replace("(", " ").replace(")", " ").split())[:ZEICHEN_JE_BEGRIFF].strip()
        if not kurz or kurz.lower() in (e.lower() for e in ergebnis):
            continue
        if summe + len(kurz) > ZEICHEN_HOECHSTENS or len(ergebnis) >= SCHLUESSELWOERTER_HOECHSTENS:
            break
        ergebnis.append(kurz)
        summe += len(kurz)
    return ergebnis


def adresse(voreilig: bool, schwelle_ende: float | None = None, schwelle_frueh: float | None = None,
            sprache: str = "de", schluesselwoerter: list[str] | None = None) -> str:
    """schwelle_ende: wie sicher das Satzende sein muss. schwelle_frueh: ab wann vorbereitet wird.
    schluesselwoerter: Namen und Begriffe, die Deepgram besonders gut erkennen soll (BYD, 2trde, Händlernamen …)."""
    ende = begrenze(schwelle_ende, SCHWELLE_ENDE)
    werte = {"model": MODELL, "encoding": "linear16", "sample_rate": ABTASTRATE_MIKROFON,
             "language_hint": sprache, "eot_threshold": ende}
    if voreilig:
        werte["eager_eot_threshold"] = min(begrenze(schwelle_frueh, SCHWELLE_FRUEH), ende)
    begriffe = begriffe_fuer_deepgram(schluesselwoerter)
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
            self._leitung = await self._verbinde(schluessel, self.schluesselwoerter)
        except InvalidStatus as fehler:
            if not self.schluesselwoerter or fehler.response.status_code != 400:
                raise AnbieterFehler(f"Deepgram nicht erreichbar: {fehler}") from fehler
            # Deepgram lehnt die Schlüsselwörter ab (etwa zu viele Token). Das Gespräch geht trotzdem: ohne sie.
            log.warning("Deepgram lehnt die Schlüsselwörter ab (%s), verbinde ohne", fehler.response.body[:200] if fehler.response.body else "")
            try:
                self._leitung = await self._verbinde(schluessel, [])
            except Exception as zweiter:
                raise AnbieterFehler(f"Deepgram nicht erreichbar: {zweiter}") from zweiter
        except Exception as fehler:
            raise AnbieterFehler(f"Deepgram nicht erreichbar: {fehler}") from fehler

    async def _verbinde(self, schluessel: str, schluesselwoerter: list[str]):
        return await connect(adresse(self.voreilig, self.schwelle_ende, self.schwelle_frueh, schluesselwoerter=schluesselwoerter),
                             additional_headers={"Authorization": f"Token {schluessel}"}, open_timeout=10)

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
