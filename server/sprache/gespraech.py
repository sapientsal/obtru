"""Der Ablauf eines Gesprächs: zuhören, antworten, sprechen, unterbrechen, messen.

Kennt keinen Anbieter, nur die Formen Zuhoerer, Denker und Sprecher.

Voreilig: Hält der Zuhörer das Ende für wahrscheinlich, wird die Antwort
schon vorbereitet. Zu hören ist sie erst, wenn das Ende sicher ist. Spricht
der Mensch doch weiter, wird sie verworfen.
"""

import asyncio
import time
from collections.abc import Awaitable, Callable
from contextlib import aclosing
from dataclasses import dataclass, field

from server.anbieter.tuer import BEGINN, ENDE, FAST_ENDE, WEITER, ZWISCHEN, Denker, Sprecher, Zuhoerer, Zuhoerereignis
from server.sprache.lautstaerke import Sprechuhr
from server.sprache.messung import Messung
from server.sprache.saetze import in_saetze

MAX_VERLAUF = 20


@dataclass
class Lauf:
    """Eine Antwort, die gerade entsteht."""

    frage: str
    freigegeben: asyncio.Event = field(default_factory=asyncio.Event)
    aufgabe: asyncio.Task | None = None
    sprechen_endet: float | None = None
    ende_erkannt: float | None = None
    erstes_wort: float | None = None
    erster_ton: float | None = None
    gesprochen: list[str] = field(default_factory=list)
    vorbereitet: bool = False


class Gespraech:
    def __init__(
        self,
        zuhoerer: Zuhoerer,
        denker: Denker,
        sprecher: Sprecher,
        anweisung: str,
        sende_ton: Callable[[bytes], Awaitable[None]],
        melde: Callable[[dict], Awaitable[None]],
        bei_antwort: Callable[[dict], Awaitable[None]] | None = None,
        voreilig: bool = True,
        uhr: Callable[[], float] = time.monotonic,
    ):
        self.zuhoerer, self.denker, self.sprecher = zuhoerer, denker, sprecher
        self.anweisung, self.sende_ton, self.melde = anweisung, sende_ton, melde
        self.bei_antwort, self.voreilig, self.uhr = bei_antwort, voreilig, uhr
        self.verlauf: list[dict] = []
        self.sprechuhr = Sprechuhr()
        self.lauf: Lauf | None = None

    async def ton(self, daten: bytes) -> None:
        """Ton vom Mikrofon."""
        self.sprechuhr.hoere(daten, self.uhr())
        await self.zuhoerer.sende(daten)

    async def laufe(self) -> None:
        try:
            async for ereignis in self.zuhoerer.ereignisse():
                await self.verarbeite(ereignis)
        finally:
            await self._brich_ab()

    async def verarbeite(self, ereignis: Zuhoerereignis) -> None:
        text = ereignis.text.strip()
        if ereignis.art == BEGINN:
            # Der Ton einer fertigen Antwort kann im Browser noch laufen, auch wenn der
            # Server längst alles geschickt hat. Deshalb geht "stopp" immer raus.
            await self.melde({"art": "stopp"})
            if self.lauf and self.lauf.freigegeben.is_set():
                await self._brich_ab(unterbrochen=True)
            await self.melde({"art": "hoert"})
        elif ereignis.art == ZWISCHEN:
            await self.melde({"art": "gehoert", "text": text, "fertig": False})
        elif ereignis.art == FAST_ENDE:
            if self.voreilig and text:
                await self._brich_ab()
                self._starte(text, vorbereitet=True)
        elif ereignis.art == WEITER:
            if self.lauf and not self.lauf.freigegeben.is_set():
                await self._brich_ab()
        elif ereignis.art == ENDE and text:
            await self.melde({"art": "gehoert", "text": text, "fertig": True})
            if not (self.lauf and not self.lauf.freigegeben.is_set() and self.lauf.frage == text):
                await self._brich_ab()
                self._starte(text, vorbereitet=False)
            jetzt = self.uhr()
            self.lauf.ende_erkannt = jetzt
            self.lauf.sprechen_endet = min(self.sprechuhr.zuletzt_gesprochen or jetzt, jetzt)
            self.lauf.freigegeben.set()
            await self.melde({"art": "denkt"})

    def _starte(self, frage: str, vorbereitet: bool) -> None:
        self.lauf = Lauf(frage=frage, vorbereitet=vorbereitet)
        self.lauf.aufgabe = asyncio.create_task(self._antworte(self.lauf))

    async def _brich_ab(self, unterbrochen: bool = False) -> None:
        lauf, self.lauf = self.lauf, None
        if lauf is None or lauf.aufgabe is None or lauf.aufgabe.done():
            return
        lauf.aufgabe.cancel()
        try:
            await lauf.aufgabe
        except (asyncio.CancelledError, Exception):
            pass
        if unterbrochen:
            await self._schliesse_ab(lauf, abgebrochen=True)

    async def _denke(self, lauf: Lauf, verlauf: list[dict]):
        async for stueck in self.denker.antworte(self.anweisung, verlauf):
            if lauf.erstes_wort is None:
                lauf.erstes_wort = self.uhr()
            yield stueck

    async def _antworte(self, lauf: Lauf) -> None:
        verlauf = self.verlauf + [{"role": "user", "content": lauf.frage}]
        try:
            # aclosing schließt die Verbindungen zu den Anbietern auch beim Abbrechen sofort.
            async with aclosing(in_saetze(self._denke(lauf, verlauf))) as saetze:
                async for satz in saetze:
                    async with aclosing(self.sprecher.sprich(satz)) as toene:
                        async for ton in toene:
                            await lauf.freigegeben.wait()
                            if lauf.erster_ton is None:
                                lauf.erster_ton = self.uhr()
                                await self.melde({"art": "spricht"})
                            await self.sende_ton(ton)
                    await lauf.freigegeben.wait()
                    lauf.gesprochen.append(satz)
                    await self.melde({"art": "antwort_text", "text": satz})
        except asyncio.CancelledError:
            raise
        except Exception as fehler:
            await lauf.freigegeben.wait()
            await self.melde({"art": "fehler", "text": str(fehler)})
            await self._schliesse_ab(lauf, abgebrochen=True, fehler=str(fehler))
            return
        await self._schliesse_ab(lauf, abgebrochen=False)

    async def _schliesse_ab(self, lauf: Lauf, abgebrochen: bool, fehler: str = "") -> None:
        """Hält Frage und Antwort im Verlauf fest und meldet die Messwerte."""
        if self.lauf is lauf:
            self.lauf = None
        antwort = " ".join(lauf.gesprochen)
        if antwort:
            self.verlauf += [{"role": "user", "content": lauf.frage}, {"role": "assistant", "content": antwort}]
            self.verlauf = self.verlauf[-MAX_VERLAUF:]
        erstes_wort = lauf.erstes_wort
        if erstes_wort is not None and lauf.ende_erkannt is not None:
            erstes_wort = max(erstes_wort, lauf.ende_erkannt)
        messung = Messung(lauf.sprechen_endet or 0.0, lauf.ende_erkannt, erstes_wort, lauf.erster_ton)
        bericht = {
            "frage": lauf.frage, "antwort": antwort, "abgebrochen": abgebrochen, "fehler": fehler,
            "vorbereitet": lauf.vorbereitet, "schritte": messung.schritte(),
            "kopf": self.denker.name, "stimme": self.sprecher.name,
        }
        await self.melde({"art": "antwort_fertig", **bericht})
        if self.bei_antwort:
            await self.bei_antwort(bericht)
