"""Ein Termin als Kalenderdatei (.ics, RFC 5545). Ohne verbundenen Kalender übernimmt jeder Kalender sie mit einem Tipp."""

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ORT = ZoneInfo("Europe/Berlin")


def _text(wert: str) -> str:
    return wert.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _utc(zeit: datetime) -> str:
    return zeit.replace(tzinfo=ORT).astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _falte(zeile: str) -> str:
    """Zeilen länger als 75 Zeichen werden umbrochen, wie es der Standard will."""
    teile, rest = [], zeile
    while len(rest) > 75:
        teile.append(rest[:75])
        rest = " " + rest[75:]
    return "\r\n".join([*teile, rest])


def datei(vorschlag: dict, jetzt: datetime | None = None) -> str:
    jetzt = jetzt or datetime.now(timezone.utc)
    if vorschlag["ganztag"]:
        ende = vorschlag["ende"] if vorschlag["ende"].date() > vorschlag["beginn"].date() else vorschlag["beginn"] + timedelta(days=1)
        zeiten = [f"DTSTART;VALUE=DATE:{vorschlag['beginn']:%Y%m%d}", f"DTEND;VALUE=DATE:{ende:%Y%m%d}"]
    else:
        zeiten = [f"DTSTART:{_utc(vorschlag['beginn'])}", f"DTEND:{_utc(vorschlag['ende'])}"]
    zeilen = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Obtru//Termine//DE", "METHOD:PUBLISH", "BEGIN:VEVENT",
              f"UID:{vorschlag['id']}@obtru", f"DTSTAMP:{jetzt.astimezone(timezone.utc):%Y%m%dT%H%M%SZ}", *zeiten,
              f"SUMMARY:{_text(vorschlag['titel'])}"]
    if vorschlag["ort"]:
        zeilen.append(f"LOCATION:{_text(vorschlag['ort'])}")
    if vorschlag["notiz"]:
        zeilen.append(f"DESCRIPTION:{_text(vorschlag['notiz'])}")
    zeilen += [f"ATTENDEE;ROLE=REQ-PARTICIPANT:mailto:{a}" for a in vorschlag["teilnehmer"]]
    zeilen += ["END:VEVENT", "END:VCALENDAR"]
    return "\r\n".join(_falte(z) for z in zeilen) + "\r\n"
