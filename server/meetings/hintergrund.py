"""Sortieren im Hintergrund: Das Meeting ist zu Ende, der Arbeitskopf wertet noch aus."""

import asyncio
from uuid import UUID

from server.archiv import tuer as archiv
from server.kern.tuer import protokolliere
from server.mitteilungen import tuer as mitteilungen
from server.meetings import ablage, sortieren

_laufend: set[asyncio.Task] = set()
_danach: list = []                   # wer nach dem Sortieren weiterarbeitet (etwa die Auswertung eines Anrufs): fn(konto, meeting)
_schritt: dict[UUID, str] = {}       # woran für ein Meeting gerade gearbeitet wird: "stimmen" oder "sortieren"


def schritt(meeting_id: UUID) -> str | None:
    """Der laufende Arbeitsschritt. None heißt: Für dieses Meeting arbeitet gerade niemand."""
    return _schritt.get(meeting_id)


def melde_an(danach) -> None:
    """Ein anderer Bereich will nach dem Sortieren weiterarbeiten. Er bekommt (konto, meeting) und darf nicht stören."""
    if danach not in _danach:
        _danach.append(danach)


def setze_schritt(meeting_id: UUID, wert: str | None) -> None:
    if wert is None:
        _schritt.pop(meeting_id, None)
    else:
        _schritt[meeting_id] = wert


async def sortiere_sicher(konto: dict, meeting_id: UUID) -> None:
    """Sortiert und hält einen Fehler fest, statt ihn weiterzugeben."""
    setze_schritt(meeting_id, "sortieren")
    try:
        await sortieren.sortiere(konto, meeting_id)
        await asyncio.to_thread(_melde_fertig, konto, meeting_id)
        meeting = await asyncio.to_thread(ablage.hole, konto, meeting_id)
        if meeting:                              # das Meeting im Wortlaut ins Archiv, durchsuchbar wie Gespräche
            archiv.nimm_auf(konto, "meeting", meeting["mitschrift"], meeting["erstellt_am"], meeting["titel"] or "", meeting_id)
            for danach in _danach:
                try:
                    await danach(konto, meeting)
                except Exception as fehler:      # was danach kommt, darf das Meeting nicht als gescheitert zeigen
                    await asyncio.to_thread(protokolliere, konto["firma_id"], "meetings", "danach", konto["id"], "fehler", None, 0,
                                            {"meeting": str(meeting_id), "fehler": str(fehler)[:300]})
    except Exception as fehler:      # Der Fehler wird festgehalten, die Mitschrift bleibt erhalten.
        await asyncio.to_thread(ablage.setze_status, konto, meeting_id, "fehler", "wird_sortiert")
        await asyncio.to_thread(protokolliere, konto["firma_id"], "meetings", "sortiert", konto["id"],
                                "fehler", None, 0, {"meeting": str(meeting_id), "fehler": str(fehler)[:300]})
    finally:
        setze_schritt(meeting_id, None)


def _melde_fertig(konto: dict, meeting_id: UUID) -> None:
    meeting = ablage.hole(konto, meeting_id)
    if meeting and meeting["status"] == "bereit":
        mitteilungen.melde(konto, "braucht_dich", "Meeting-Ergebnis ist fertig", f"„{meeting['titel'] or 'Meeting'}“ wartet auf deine Freigabe.",
                           "heute", f"meeting:{meeting_id}")


def starte(ablauf) -> asyncio.Task:
    """Lässt etwas im Hintergrund laufen und hält es fest, bis es fertig ist."""
    aufgabe = asyncio.get_running_loop().create_task(ablauf)
    _laufend.add(aufgabe)
    aufgabe.add_done_callback(_laufend.discard)
    return aufgabe


def starte_sortieren(konto: dict, meeting_id: UUID) -> asyncio.Task:
    """Startet das Sortieren, ohne darauf zu warten."""
    setze_schritt(meeting_id, "sortieren")       # gilt sofort, nicht erst wenn die Hintergrundarbeit anläuft
    return starte(sortiere_sicher(konto, meeting_id))


def starte_nacherzaehltes(konto: dict, gespraech: list[dict]) -> asyncio.Task | None:
    """Macht aus einem Nacherzähl-Gespräch ein Meeting und sortiert es. Ohne Aussage des Menschen geschieht nichts.

    gespraech: Liste aus {"role": "user" | "assistant", "content": text}.
    """
    if not any(n.get("role") == "user" and str(n.get("content", "")).strip() for n in gespraech):
        return None
    mitschrift = [{"wer": konto["name"] if n["role"] == "user" else "Obtru", "text": n["content"]} for n in gespraech]

    async def ablauf() -> None:
        meeting_id = await asyncio.to_thread(ablage.lege_an, konto, "nacherzaehlt", mitschrift)
        await sortiere_sicher(konto, meeting_id)

    return starte(ablauf())
