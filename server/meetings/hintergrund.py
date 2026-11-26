"""Sortieren im Hintergrund: Das Meeting ist zu Ende, der Arbeitskopf wertet noch aus."""

import asyncio
from uuid import UUID

from server.kern.tuer import protokolliere
from server.meetings import ablage, sortieren

_laufend: set[asyncio.Task] = set()


async def _sortiere(konto: dict, meeting_id: UUID) -> None:
    try:
        await sortieren.sortiere(konto, meeting_id)
    except Exception as fehler:      # Der Fehler wird festgehalten, die Mitschrift bleibt erhalten.
        await asyncio.to_thread(ablage.setze_status, konto, meeting_id, "fehler", "wird_sortiert")
        await asyncio.to_thread(protokolliere, konto["firma_id"], "meetings", "sortiert", konto["id"],
                                "fehler", None, 0, {"meeting": str(meeting_id), "fehler": str(fehler)[:300]})


def starte_sortieren(konto: dict, meeting_id: UUID) -> asyncio.Task:
    """Startet das Sortieren, ohne darauf zu warten."""
    aufgabe = asyncio.get_running_loop().create_task(_sortiere(konto, meeting_id))
    _laufend.add(aufgabe)
    aufgabe.add_done_callback(_laufend.discard)
    return aufgabe


def starte_nacherzaehltes(konto: dict, gespraech: list[dict]) -> asyncio.Task | None:
    """Macht aus einem Nacherzähl-Gespräch ein Meeting und sortiert es. Ohne Aussage des Menschen geschieht nichts.

    gespraech: Liste aus {"role": "user" | "assistant", "content": text}.
    """
    if not any(n.get("role") == "user" and str(n.get("content", "")).strip() for n in gespraech):
        return None
    mitschrift = [{"wer": konto["name"] if n["role"] == "user" else "Obtru", "text": n["content"]} for n in gespraech]

    async def ablauf() -> None:
        meeting_id = await asyncio.to_thread(ablage.lege_an, konto, "nacherzaehlt", mitschrift)
        await _sortiere(konto, meeting_id)

    aufgabe = asyncio.get_running_loop().create_task(ablauf())
    _laufend.add(aufgabe)
    aufgabe.add_done_callback(_laufend.discard)
    return aufgabe
