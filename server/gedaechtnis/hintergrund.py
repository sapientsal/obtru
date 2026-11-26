"""Lernen im Hintergrund: Das Gespräch ist zu Ende, der Arbeitskopf sortiert noch."""

import asyncio
from uuid import UUID

from server.gedaechtnis import lernen
from server.kern.tuer import protokolliere

_laufend: dict[UUID, asyncio.Task] = {}


def lernt(konto_id: UUID) -> bool:
    """Wahr, solange für dieses Konto noch sortiert wird."""
    aufgabe = _laufend.get(konto_id)
    return aufgabe is not None and not aufgabe.done()


async def _lerne(konto: dict, gespraech: list[dict], herkunft: str | None) -> None:
    try:
        await lernen.lerne(konto, gespraech, herkunft)
    except Exception as fehler:      # Ein Fehler beim Lernen darf nie ein Gespräch stören, aber er wird festgehalten.
        await asyncio.to_thread(protokolliere, konto["firma_id"], "gedaechtnis", "gelernt", konto["id"],
                                "fehler", None, 0, {"fehler": str(fehler)[:300]})


def starte_lernen(konto: dict, gespraech: list[dict], herkunft: str | None = None) -> None:
    """Startet das Lernen, ohne darauf zu warten. Läuft schon eines, wird danach weitergelernt."""
    vorher = _laufend.get(konto["id"])

    async def nacheinander() -> None:
        if vorher is not None and not vorher.done():
            await asyncio.wait([vorher])
        await _lerne(konto, gespraech, herkunft)

    _laufend[konto["id"]] = asyncio.get_running_loop().create_task(nacheinander())
