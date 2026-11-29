"""Die Termine aus dem Google Kalender holen, für Konten ohne Outlook. Sie landen dort, wo auch die Outlook-Termine stehen.

So sehen Briefing, Gespräch und die Prüfung auf Überschneidungen die Termine, ganz gleich, welcher Kalender verbunden ist.
"""

import asyncio
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from server.anbieter import tuer as anbieter
from server.anbindungen import tuer as anbindungen
from server.post import ablage

ADAPTER = "google_kalender"
VORAUS_TAGE = 14
ORT = ZoneInfo("Europe/Berlin")
_hintergrund: set = set()


async def gleiche_ab(konto: dict) -> dict | None:
    """Holt die Termine von gestern bis in zwei Wochen. None, wenn kein Google Kalender verbunden ist oder Outlook die Termine bringt."""
    verbunden = await asyncio.to_thread(anbindungen.verbindungen, konto)
    if "outlook" in verbunden or ADAPTER not in verbunden:
        return None
    zugang = await anbindungen.google_kalender_zugang(konto)
    if zugang is None:
        return None
    heute = datetime.now(ORT).replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=None)
    try:
        termine = await anbieter.google_kalender.termine(zugang, heute - timedelta(days=1), heute + timedelta(days=VORAUS_TAGE))
    except anbieter.AnbieterFehler as fehler:
        await asyncio.to_thread(anbindungen.melde_verbindung, konto, ADAPTER, str(fehler))
        raise
    await asyncio.to_thread(ablage.ersetze_termine, konto, termine)
    await asyncio.to_thread(anbindungen.melde_verbindung, konto, ADAPTER, abgerufen=True)
    return {"termine": len(termine)}


def starte(konto: dict) -> None:
    """Direkt nach dem Verbinden: gleich die Termine holen."""
    async def sicher() -> None:
        try:
            await gleiche_ab(konto)
        except Exception:
            pass                                 # der Fehler steht schon an der Verbindung, der nächste Lauf versucht es wieder

    aufgabe = asyncio.get_running_loop().create_task(sicher())
    _hintergrund.add(aufgabe)
    aufgabe.add_done_callback(_hintergrund.discard)


def bei_trennen(konto: dict) -> None:
    """Wird der Google Kalender getrennt, verschwinden seine Termine (wenn nicht Outlook sie bringt)."""
    if "outlook" not in anbindungen.verbindungen(konto):
        ablage.ersetze_termine(konto, [])
