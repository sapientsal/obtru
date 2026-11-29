"""Ein Lauf eines Agenten, so wie ihn die Module melden: beginnen, Schritte, Ergebnis.

    async with agenten.lauf(konto, "browser", "Händler aus HubSpot lesen") as lauf:
        lauf.schritt("Öffne Deal 3 von 101", 3, 101)
        lauf.ergebnis = "101 Händler gelesen"

Endet der Block mit einem Fehler, steht der Lauf als Fehler da und der Fehler geht weiter. Fängt das Modul den Fehler
selbst ab, setzt es lauf.fehler. lauf.vergessen: Der Lauf hat nichts bewirkt und muss nicht stehen bleiben. Das Melden darf die
eigentliche Arbeit nie stören: Klappt das Festhalten nicht, arbeitet das Modul trotzdem weiter.
"""

import asyncio
import logging
import re
import time
from contextlib import asynccontextmanager
from uuid import UUID

from server.agenten import ablage
from server.mitteilungen import tuer as mitteilungen

AGENTEN = {
    "post": ("Post-Agent", "Holt Listen aus Gmail, sendet freigegebene Mails und liest Antworten."),
    "browser": ("Browser-Agent", "Liest HubSpot und die anderen Portale im Browser."),
    "schreib": ("Schreib-Agent", "Ordnet Listen den Händlern zu, schreibt und ändert Entwürfe."),
}
TAKT_SEKUNDEN = 1.0                   # Zwischenstände höchstens einmal je Sekunde festhalten
VON = re.compile(r"(\d+) von (\d+)")       # „Öffne Zeile 25 von 101 …“: daraus wird der Fortschrittsbalken
log = logging.getLogger(__name__)


class Lauf:
    def __init__(self, konto: dict, lauf_id: UUID | None):
        self.konto, self.id = konto, lauf_id
        self.ergebnis, self.fehler, self.vergessen = "", "", False
        self._zuletzt = 0.0

    def schritt(self, text: str, fortschritt: int | None = None, gesamt: int | None = None) -> None:
        if fortschritt is None and (treffer := VON.search(text)):
            fortschritt, gesamt = int(treffer.group(1)), int(treffer.group(2))
        jetzt = time.monotonic()
        if self.id is None or (jetzt - self._zuletzt < TAKT_SEKUNDEN and fortschritt != gesamt):
            return
        self._zuletzt = jetzt
        try:
            ablage.schritt(self.konto, self.id, text, fortschritt, gesamt)
        except Exception:
            log.exception("Schritt eines Agenten ließ sich nicht festhalten")



def melde_fehler(konto: dict, agent: str, aufgabe: str, fehler: str, lauf_id: UUID) -> None:
    """Ein gescheiterter Lauf meldet sich aufs Handy (wenn die Person das will)."""
    mitteilungen.melde(konto, "fehler", f"{AGENTEN[agent][0]}: {aufgabe}"[:120], f"Hat nicht geklappt: {fehler}"[:400], "agenten", f"lauf:{lauf_id}")

@asynccontextmanager
async def lauf(konto: dict, agent: str, aufgabe: str, plan_id: UUID | None = None):
    if agent not in AGENTEN:
        raise ValueError(f"Diesen Agenten gibt es nicht: {agent}")
    try:
        lauf_id = await asyncio.to_thread(ablage.beginne, konto, agent, aufgabe, plan_id)
    except Exception:
        log.exception("Lauf eines Agenten ließ sich nicht beginnen")
        lauf_id = None
    jetzt = Lauf(konto, lauf_id)
    try:
        yield jetzt
    except BaseException as fehler:
        if lauf_id is not None:
            try:
                await asyncio.to_thread(ablage.beende, konto, lauf_id, jetzt.ergebnis, str(fehler)[:300] or type(fehler).__name__)
            except Exception:
                log.exception("Lauf eines Agenten ließ sich nicht beenden")
            if isinstance(fehler, Exception):          # abgebrochen (etwa beim Herunterfahren) ist kein Fehler, den man melden muss
                await asyncio.to_thread(melde_fehler, konto, agent, aufgabe, str(fehler)[:300] or type(fehler).__name__, lauf_id)
        raise
    if lauf_id is not None:
        try:
            await asyncio.to_thread(ablage.beende, konto, lauf_id, jetzt.ergebnis, jetzt.fehler, jetzt.vergessen)
        except Exception:
            log.exception("Lauf eines Agenten ließ sich nicht beenden")
        if jetzt.fehler:
            await asyncio.to_thread(melde_fehler, konto, agent, aufgabe, jetzt.fehler, lauf_id)
