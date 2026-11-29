"""Microsoft: Termine im Outlook-Kalender anlegen, ändern und absagen (Graph, Recht Calendars.ReadWrite).

Aufgerufen wird das nur nach dem Ja der Person (Werkzeug „termin_eintragen“ über die Freigaben).
Hat ein Termin Teilnehmer, verschickt Microsoft selbst die Einladung oder die Absage.
"""

import httpx

from server.anbieter.form import AnbieterFehler
from server.anbieter.microsoft import GRAPH, ZEITZONE


class OhneSchreibrecht(AnbieterFehler):
    """Die Verbindung erlaubt nur das Lesen des Kalenders. Die Person muss Outlook einmal neu verbinden."""


def als_ereignis(termin: dict) -> dict:
    """Unsere Form (titel, beginn, ende als 2026-12-04T10:00:00 deutscher Zeit, ganztag, ort, teilnehmer, notiz) für Graph."""
    ganztag = bool(termin.get("ganztag"))
    zeit = (lambda t: t[:10] + "T00:00:00") if ganztag else (lambda t: t[:19])
    ereignis = {"subject": termin["titel"], "isAllDay": ganztag,
                "start": {"dateTime": zeit(termin["beginn"]), "timeZone": ZEITZONE},
                "end": {"dateTime": zeit(termin["ende"]), "timeZone": ZEITZONE},
                "location": {"displayName": termin.get("ort") or ""},
                "attendees": [{"emailAddress": {"address": a}, "type": "required"} for a in termin.get("teilnehmer") or []]}
    if termin.get("notiz"):
        ereignis["body"] = {"contentType": "text", "content": termin["notiz"]}
    return ereignis


async def _rufe(methode: str, zugang: str, pfad: str, daten: dict | None = None) -> dict:
    try:
        async with httpx.AsyncClient(timeout=30) as kunde:
            antwort = await kunde.request(methode, f"{GRAPH}{pfad}", json=daten, headers={"Authorization": f"Bearer {zugang}"})
    except httpx.HTTPError as fehler:
        raise AnbieterFehler(f"Microsoft nicht erreichbar: {fehler}") from fehler
    if antwort.status_code == 403:
        raise OhneSchreibrecht("Outlook erlaubt Obtru noch kein Eintragen. Bitte unter Anbindungen Outlook einmal neu verbinden.")
    if antwort.status_code == 404:
        raise AnbieterFehler("Diesen Termin gibt es im Outlook-Kalender nicht mehr")
    if antwort.status_code >= 400:
        raise AnbieterFehler(f"Microsoft {antwort.status_code}: {antwort.text[:200]}")
    return antwort.json() if antwort.content else {}


async def lege_an(zugang: str, termin: dict) -> str:
    """Legt den Termin an und gibt seine Kennung bei Microsoft zurück."""
    return (await _rufe("POST", zugang, "/me/events", als_ereignis(termin)))["id"]


async def aendere(zugang: str, fremd_id: str, termin: dict) -> None:
    await _rufe("PATCH", zugang, f"/me/events/{fremd_id}", als_ereignis(termin))


async def sage_ab(zugang: str, fremd_id: str) -> None:
    """Löscht den Termin. Ist die Person Organisatorin, bekommen die Teilnehmer von Microsoft eine Absage."""
    await _rufe("DELETE", zugang, f"/me/events/{fremd_id}")
