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
from server.sprache import hoeren, sprechbar
from server.sprache.lautstaerke import Sprechuhr
from server.sprache.messung import Messung

MAX_VERLAUF = 20
MAX_MITSCHRIFT = 400
NACHGESEHEN = "(Du hast nachgesehen und sagst jetzt, was du gefunden hast.)"     # steht im Verlauf an der Stelle der Person
WARM_NACH_SEKUNDEN = 20.0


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
    text: str = ""
    gemeldet: str = ""
    verbrauch: dict = field(default_factory=lambda: {"denken": {}, "sprechen": {}})
    vorbereitet: bool = False
    eroeffnung: bool = False
    fertig: str | None = None      # ein fertiger Text (vom starken Kopf), der nur noch gesprochen wird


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
        bei_ruhe: Callable[[], Awaitable[None]] | None = None,
        uhr: Callable[[], float] = time.monotonic,
        aussprache: dict[str, str] | None = None,
    ):
        self.zuhoerer, self.denker, self.sprecher = zuhoerer, denker, sprecher
        self.anweisung, self.sende_ton, self.melde = anweisung, sende_ton, melde
        self.bei_antwort, self.voreilig, self.uhr = bei_antwort, voreilig, uhr
        self.verlauf: list[dict] = []
        # Das ganze Gespräch, ohne Kürzung. Daraus lernt das Gedächtnis danach.
        self.mitschrift: list[dict] = []
        self.sprechuhr = Sprechuhr()
        self.lauf: Lauf | None = None
        self._zuletzt_warm: float | None = None
        self._nebenbei: set[asyncio.Task] = set()
        # Verbrauch vorbereiteter Antworten, die verworfen wurden. Sie kosten trotzdem.
        self._verworfen: list[dict] = []
        self._spaeter: list[tuple[str, str]] = []   # was Obtru von sich aus sagen will, sobald er nicht mehr spricht: (hinweis oder text, Inhalt)
        self.aussprache = aussprache or {}      # Wörter, die die Stimme sonst falsch sagt: Wort → wie sie es sagen soll
        self.bei_ruhe = bei_ruhe                # was geschieht, wenn die Person nur „Stopp“ sagt (etwa laufende Agenten anhalten)
        self._angefangen = ""                   # ein halber Satz, nach dem Obtru kurz wartet, ob noch etwas kommt
        self._wartet: asyncio.Task | None = None

    async def ton(self, daten: bytes) -> None:
        """Ton vom Mikrofon."""
        self.sprechuhr.hoere(daten, self.uhr())
        await self.zuhoerer.sende(daten)

    async def laufe(self) -> None:
        try:
            async for ereignis in self.zuhoerer.ereignisse():
                await self.verarbeite(ereignis)
        finally:
            self._warte_nicht_mehr()
            await self._brich_ab()

    async def verarbeite(self, ereignis: Zuhoerereignis) -> None:
        text = ereignis.text.strip()
        if ereignis.art == BEGINN:
            # Der Ton einer fertigen Antwort kann im Browser noch laufen, auch wenn der
            # Server längst alles geschickt hat. Deshalb geht "stopp" immer raus.
            await self.melde({"art": "stopp"})
            self.waerme()
            self._warte_nicht_mehr()               # die Person spricht weiter: der halbe Satz bleibt liegen und wird ergänzt
            if self.lauf and self.lauf.freigegeben.is_set():
                await self._brich_ab(unterbrochen=True)
            await self.melde({"art": "hoert"})
        elif ereignis.art == ZWISCHEN:
            await self.melde({"art": "gehoert", "text": self._ganz(text), "fertig": False})
        elif ereignis.art == FAST_ENDE:
            # Vorbereitet wird auch ein Satz, der unfertig klingt: Gesprochen wird er erst, wenn die Person wirklich fertig ist.
            # So kostet das Warten auf das Satzende keine Denkzeit obendrauf (Analyse vom 03.12.2026).
            if self.voreilig and text and not hoeren.ist_ruhe(text):
                await self._brich_ab()
                self._starte(self._ganz(text), vorbereitet=True)
        elif ereignis.art == WEITER:
            if self.lauf and not self.lauf.freigegeben.is_set():
                await self._brich_ab()
        elif ereignis.art == ENDE and text:
            ganz, self._angefangen = self._ganz(text), ""
            await self.melde({"art": "gehoert", "text": ganz, "fertig": True})
            if hoeren.ist_ruhe(text):              # nur „Stopp“: still sein, nichts antworten
                await self._brich_ab()
                await self.melde({"art": "still"})
                if self.bei_ruhe:
                    await self.bei_ruhe()
            elif hoeren.unvollstaendig(ganz):      # ein halber Satz: kurz warten, ob noch etwas kommt
                if not (self.lauf and not self.lauf.freigegeben.is_set() and self.lauf.frage == ganz):
                    await self._brich_ab()         # die schon vorbereitete Antwort auf genau diesen Satz bleibt liegen
                self._angefangen = ganz
                self._wartet = asyncio.create_task(self._nach_geduld(ganz))
            else:
                await self._gib_frei(ganz)

    def _ganz(self, text: str) -> str:
        """Das Gehörte samt dem halben Satz davor, auf den Obtru gewartet hat."""
        return f"{self._angefangen} {text}".strip() if self._angefangen else text

    def _warte_nicht_mehr(self) -> None:
        if self._wartet and not self._wartet.done():
            self._wartet.cancel()
        self._wartet = None

    async def _nach_geduld(self, text: str) -> None:
        """Kam nach dem halben Satz nichts mehr, antwortet Obtru doch darauf (er fragt dann meist nach)."""
        await asyncio.sleep(hoeren.GEDULD_SEKUNDEN)
        if self._angefangen == text:
            self._angefangen, self._wartet = "", None
            await self._gib_frei(text)

    async def _gib_frei(self, text: str) -> None:
        """Die Person ist fertig: Die Antwort darauf darf gesprochen werden (eine schon vorbereitete wird benutzt)."""
        if not (self.lauf and not self.lauf.freigegeben.is_set() and self.lauf.frage == text):
            await self._brich_ab()
            self._starte(text, vorbereitet=False)
        jetzt = self.uhr()
        self.lauf.ende_erkannt = jetzt
        self.lauf.sprechen_endet = min(self.sprechuhr.zuletzt_gesprochen or jetzt, jetzt)
        self.lauf.freigegeben.set()
        await self.melde({"art": "denkt"})

    def eroeffne(self, hinweis: str) -> None:
        """Obtru spricht zuerst, zum Beispiel im Kennenlernen. hinweis sagt ihm, womit er beginnt."""
        self._starte(hinweis, vorbereitet=False)
        jetzt = self.uhr()
        self.lauf.eroeffnung = True
        self.lauf.ende_erkannt = self.lauf.sprechen_endet = jetzt
        self.lauf.freigegeben.set()

    def melde_dich(self, hinweis: str) -> None:
        """Obtru spricht von sich aus, zum Beispiel wenn eine Antwort aus einem Portal da ist. Spricht er gerade, danach."""
        if self.lauf is None:
            self.eroeffne(hinweis)
        else:
            self._spaeter.append(("hinweis", hinweis))

    def sage(self, text: str) -> None:
        """Obtru spricht einen fertigen Text, etwa die Antwort des starken Kopfs, ohne den Gesprächskopf noch einmal zu
        fragen. Spricht er gerade, danach."""
        if not text.strip():
            return
        if self.lauf is None:
            self._sage_jetzt(text.strip())
        else:
            self._spaeter.append(("text", text.strip()))

    def _sage_jetzt(self, text: str) -> None:
        self.eroeffne(NACHGESEHEN)
        self.lauf.fertig = text

    def frage_getippt(self, frage: str) -> None:
        """Eine Frage, die nicht gesprochen, sondern angetippt wurde. Sie zählt wie eine gesprochene."""
        self._starte(frage, vorbereitet=False)
        self.lauf.ende_erkannt = self.lauf.sprechen_endet = self.uhr()
        self.lauf.freigegeben.set()

    async def getippt(self, text: str) -> None:
        """Mitten im Gespräch getippt statt gesprochen, etwa weil ein Anruf das Mikrofon belegt. Zählt wie gesprochen;
        eine laufende Antwort wird dafür abgebrochen."""
        text = " ".join(text.split())[:500]
        if not text:
            return
        await self.melde({"art": "stopp"})
        if self.lauf and self.lauf.aufgabe and not self.lauf.aufgabe.done():
            await self._brich_ab(unterbrochen=self.lauf.freigegeben.is_set())
        await self.melde({"art": "gehoert", "text": text, "fertig": True})
        self.frage_getippt(text)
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
        elif lauf.verbrauch["denken"] or lauf.verbrauch["sprechen"]:
            self._verworfen.append(lauf.verbrauch)

    def waerme(self) -> None:
        """Hält die Verbindung zum Gesprächskopf offen. Läuft nebenher, blockiert nichts."""
        jetzt = self.uhr()
        if self._zuletzt_warm is not None and jetzt - self._zuletzt_warm < WARM_NACH_SEKUNDEN:
            return
        self._zuletzt_warm = jetzt
        aufgabe = asyncio.create_task(self.denker.waerme())
        self._nebenbei.add(aufgabe)
        aufgabe.add_done_callback(self._nebenbei.discard)

    async def _pumpe(self, lauf: Lauf, verlauf: list[dict], schlange: asyncio.Queue) -> None:
        """Holt die Antwort des Gesprächskopfs. Startet sofort, ohne auf die Stimme zu warten."""
        if lauf.fertig is not None:                # der Text steht schon fest: nur noch sprechen
            lauf.erstes_wort, lauf.text = self.uhr(), lauf.fertig
            schlange.put_nowait(lauf.fertig)
            schlange.put_nowait(None)
            return
        try:
            async with aclosing(self.denker.antworte(self.anweisung, verlauf, lauf.verbrauch["denken"])) as strom:
                async for stueck in strom:
                    if lauf.erstes_wort is None:
                        lauf.erstes_wort = self.uhr()
                    lauf.text += stueck
                    schlange.put_nowait(stueck)
            schlange.put_nowait(None)
        except Exception as fehler:
            schlange.put_nowait(fehler)

    @staticmethod
    async def _lies(schlange: asyncio.Queue):
        while (stueck := await schlange.get()) is not None:
            if isinstance(stueck, Exception):
                raise stueck
            yield stueck

    async def _melde_text(self, lauf: Lauf) -> None:
        if lauf.text.strip() != lauf.gemeldet:
            lauf.gemeldet = lauf.text.strip()
            await self.melde({"art": "antwort_text", "text": lauf.gemeldet})

    async def _antworte(self, lauf: Lauf) -> None:
        verlauf = self.verlauf + [{"role": "user", "content": lauf.frage}]
        schlange: asyncio.Queue = asyncio.Queue()
        pumpe = asyncio.create_task(self._pumpe(lauf, verlauf, schlange))
        self._zuletzt_warm = self.uhr()
        try:
            # aclosing schließt die Verbindungen zu den Anbietern auch beim Abbrechen sofort.
            # Zur Stimme gehen nur ganze, sprechbare Stücke; die Karte rechnet die Stelle im angezeigten Text zurück.
            karte = sprechbar.Karte()
            stuecke = sprechbar.stuecke(self._lies(schlange), karte, self.aussprache)
            async with aclosing(self.sprecher.sprich(stuecke, lauf.verbrauch["sprechen"])) as toene:
                async for ton in toene:
                    await lauf.freigegeben.wait()
                    if lauf.erster_ton is None:
                        lauf.erster_ton = self.uhr()
                        await self.melde({"art": "spricht"})
                    await self._melde_text(lauf)
                    # Bis zu welchem Buchstaben dieses Stück Ton reicht (falls der Anbieter es weiß).
                    await self.melde({"art": "ton", "zeichen": karte.zurueck(lauf.verbrauch["sprechen"].get("gesprochen"))})
                    await self.sende_ton(ton)
            await lauf.freigegeben.wait()
            await self._melde_text(lauf)
        except asyncio.CancelledError:
            raise
        except Exception as fehler:
            await lauf.freigegeben.wait()
            await self.melde({"art": "fehler", "text": str(fehler)})
            await self._schliesse_ab(lauf, abgebrochen=True, fehler=str(fehler))
            return
        finally:
            pumpe.cancel()
        await self._schliesse_ab(lauf, abgebrochen=False)

    async def _schliesse_ab(self, lauf: Lauf, abgebrochen: bool, fehler: str = "") -> None:
        """Hält Frage und Antwort im Verlauf fest und meldet die Messwerte."""
        if self.lauf is lauf:
            self.lauf = None
        antwort = lauf.text.strip() if lauf.erster_ton is not None else ""
        if antwort:
            self.verlauf += [{"role": "user", "content": lauf.frage}, {"role": "assistant", "content": antwort}]
            self.verlauf = self.verlauf[-MAX_VERLAUF:]
            if not lauf.eroeffnung:
                self.mitschrift.append({"role": "user", "content": lauf.frage})
            self.mitschrift.append({"role": "assistant", "content": antwort})
            self.mitschrift = self.mitschrift[-MAX_MITSCHRIFT:]
        erstes_wort = lauf.erstes_wort
        if erstes_wort is not None and lauf.ende_erkannt is not None:
            erstes_wort = max(erstes_wort, lauf.ende_erkannt)
        messung = Messung(lauf.sprechen_endet or 0.0, lauf.ende_erkannt, erstes_wort, lauf.erster_ton)
        bericht = {
            "frage": "" if lauf.eroeffnung else lauf.frage, "antwort": antwort, "eroeffnung": lauf.eroeffnung, "abgebrochen": abgebrochen, "fehler": fehler,
            "vorbereitet": lauf.vorbereitet, "schritte": messung.schritte(),
            "kopf": self.denker.name, "stimme": self.sprecher.name,
            "verbrauch": lauf.verbrauch, "verworfen": self._verworfen,
        }
        self._verworfen = []
        await self.melde({"art": "antwort_fertig", **bericht})
        if self.bei_antwort:
            await self.bei_antwort(bericht)
        if self._spaeter and self.lauf is None:
            art, text = self._spaeter.pop(0)
            self._sage_jetzt(text) if art == "text" else self.eroeffne(text)
