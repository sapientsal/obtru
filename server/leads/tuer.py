"""Die Tür der Lead-Recherche: Suchplan, Signal-Finder und Funde (Entscheidung 041)."""

import asyncio

from server.leads.ablage import halte_alle_an as _halte_suche_an
from server.leads.funde import halte_kontaktsuche_an
from server.leads.handy import halte_an as _halte_handy_an
from server.leads.funde import raeume_auf
from server.leads import anrufgespraech
from server.leads import gespraech as _gespraech
from server.leads.anrufgespraech import karten_namen, karten_saetze
from server.leads.briefing import briefing, erinnere
from server.leads.wege import router


def als_text(konto: dict) -> str:
    """Für das Wissen des Gesprächskopfs: Lead-Recherche und Anrufliste."""
    return "\n\n".join(teil for teil in (_gespraech.als_text(konto), anrufgespraech.als_text(konto)) if teil)


def aus_gespraech(konto: dict, antwort: str, gesagt: list[str], sprich, zeige) -> bool:
    """Die festen Sätze des Bereichs: Suchplan hinlegen, bestätigen, Anrufergebnis eintragen."""
    return anrufgespraech.aus_gespraech(konto, antwort, gesagt, sprich) or _gespraech.aus_gespraech(konto, antwort, gesagt, sprich, zeige)


def halte_alle_an() -> int:
    """Beim Start des Servers: Was gerade suchte, endete mit dem Neustart."""
    return _halte_suche_an() + halte_kontaktsuche_an() + _halte_handy_an()


async def taeglich(konto: dict) -> int:
    """Der tägliche Lauf vor dem Briefing: löscht, was die Fristen aus 041 verlangen (in allen Firmen; mehrfaches Rufen schadet
    nicht), und erinnert die Person an Fristen ihrer Funde."""
    await asyncio.to_thread(raeume_auf)
    return await asyncio.to_thread(erinnere, konto)


__all__ = ["als_text", "aus_gespraech", "halte_alle_an", "briefing", "karten_namen", "karten_saetze", "router", "taeglich"]
