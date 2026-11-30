"""Die Tür der Lead-Recherche: Suchplan, Signal-Finder und Funde (Entscheidung 041)."""

import asyncio

from server.leads.ablage import halte_alle_an
from server.leads.funde import raeume_auf
from server.leads.gespraech import als_text, aus_gespraech
from server.leads.wege import router


async def raeume_nachts_auf(konto: dict) -> int:
    """Für den nächtlichen Lauf: löscht Funde, die älter als 30 Tage sind (in allen Firmen; mehrfaches Rufen schadet nicht)."""
    return await asyncio.to_thread(raeume_auf)


__all__ = ["als_text", "aus_gespraech", "halte_alle_an", "raeume_nachts_auf", "router"]
