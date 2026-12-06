import uuid
from datetime import datetime, timezone

from server.termine import ics
from tests.termine.conftest import wunsch


def test_kalenderdatei():
    v = {**wunsch(notiz="Liste, Preise; mitbringen"), "id": uuid.UUID(int=1)}
    text = ics.datei(v, jetzt=datetime(2026, 11, 30, 8, 0, tzinfo=timezone.utc))
    zeilen = text.split("\r\n")
    assert zeilen[:4] == ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Obtru//Termine//DE", "METHOD:PUBLISH"]
    assert "DTSTART:20261204T090000Z" in zeilen and "DTEND:20261204T100000Z" in zeilen          # 10 Uhr deutscher Winterzeit
    assert "DESCRIPTION:Liste\\, Preise\; mitbringen" in zeilen and "ATTENDEE;ROLE=REQ-PARTICIPANT:mailto:tim@unfold.test" in zeilen
    assert text.endswith("END:VCALENDAR\r\n")
    ganz = ics.datei({**v, "ganztag": True, "ende": v["beginn"]})
    assert "DTSTART;VALUE=DATE:20261204" in ganz and "DTEND;VALUE=DATE:20261205" in ganz


def test_lange_zeilen_werden_gefaltet():
    gefaltet = ics._falte("SUMMARY:" + "x" * 100)
    assert all(len(z) <= 75 for z in gefaltet.split("\r\n")) and gefaltet.split("\r\n")[1].startswith(" ")
