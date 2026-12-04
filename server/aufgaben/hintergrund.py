"""Erkennen im Hintergrund: Das Gespräch ist zu Ende, der Arbeitskopf sucht noch nach Aufgaben."""

import asyncio
from uuid import UUID

from server.aufgaben import erkennen
from server.kern.tuer import protokolliere

_laufend: dict[UUID, asyncio.Task] = {}


def sortiert(konto_id: UUID) -> bool:
    """Wahr, solange für dieses Konto noch nach Aufgaben gesucht wird."""
    aufgabe = _laufend.get(konto_id)
    return aufgabe is not None and not aufgabe.done()


async def _erkenne(konto: dict, gespraech: list[dict]) -> None:
    try:
        await erkennen.erkenne(konto, gespraech)
    except Exception as fehler:      # Ein Fehler hier darf nie ein Gespräch stören, aber er wird festgehalten.
        await asyncio.to_thread(protokolliere, konto["firma_id"], "aufgaben", "erkannt", konto["id"],
                                "fehler", None, 0, {"fehler": str(fehler)[:300]})


def starte_erkennen(konto: dict, gespraech: list[dict]) -> None:
    """Startet die Suche, ohne darauf zu warten. Läuft schon eine, wird danach weitergesucht."""
    vorher = _laufend.get(konto["id"])

    async def nacheinander() -> None:
        if vorher is not None and not vorher.done():
            await asyncio.wait([vorher])
        await _erkenne(konto, gespraech)

    _laufend[konto["id"]] = asyncio.get_running_loop().create_task(nacheinander())
