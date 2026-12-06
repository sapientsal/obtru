from datetime import datetime
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest

from server.anbieter import google_kalender as google
from server.anbieter.form import AnbieterFehler

TERMIN = {"titel": "Preisliste mit Tim", "beginn": "2026-12-04T10:00:00", "ende": "2026-12-04T11:00:00", "ganztag": False,
          "ort": "Büro", "teilnehmer": ["tim@unfold.test"], "notiz": "Liste"}


def test_anmelde_adresse_bittet_nur_um_termine(monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "app.apps.googleusercontent.com")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "geheim")
    werte = parse_qs(urlsplit(google.anmelde_adresse("https://server/rueckweg", "z")).query)
    assert werte["scope"] == ["openid email https://www.googleapis.com/auth/calendar.events"]
    assert werte["access_type"] == ["offline"] and werte["prompt"] == ["consent"] and werte["state"] == ["z"]
    assert "geheim" not in str(werte)
    monkeypatch.delenv("GOOGLE_CLIENT_SECRET")
    with pytest.raises(AnbieterFehler, match="GOOGLE_CLIENT_SECRET"):
        google.anmelde_adresse("https://server/rueckweg", "z")


def test_termin_wird_gedeutet_und_zurueckgeschrieben():
    roh = {"id": "ev1", "summary": " Jour fixe ", "start": {"dateTime": "2026-12-03T09:00:00+01:00"}, "end": {"dateTime": "2026-12-03T10:00:00+01:00"},
           "attendees": [{"email": "ich@x.test", "self": True}, {"email": "tim@unfold.test", "displayName": "Tim"}], "hangoutLink": "https://meet"}
    t = google.deute_termin(roh)
    assert (t["titel"], t["beginn"], t["ende"], t["teilnehmer"], t["online"], t["ganztag"]) == (
        "Jour fixe", "2026-12-03T09:00:00", "2026-12-03T10:00:00", ["Tim"], True, False)
    ganz = google.deute_termin({"id": "ev2", "start": {"date": "2026-12-05"}, "end": {"date": "2026-12-06"}, "status": "cancelled"})
    assert ganz["beginn"] == "2026-12-05T00:00:00" and ganz["ganztag"] and ganz["abgesagt"] and ganz["titel"] == "Ohne Titel"
    e = google.als_ereignis(TERMIN)
    assert e["start"] == {"dateTime": "2026-12-04T10:00:00", "timeZone": "Europe/Berlin"} and e["attendees"] == [{"email": "tim@unfold.test"}]
    assert google.als_ereignis({**TERMIN, "ganztag": True, "ende": "2026-12-05T00:00:00"})["end"] == {"date": "2026-12-05"}


@pytest.fixture
def api(monkeypatch):
    gerufen, antworten = [], []

    class Kunde:
        def __init__(self, **k):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def request(self, methode, adresse, params=None, json=None, headers=None):
            gerufen.append((methode, adresse, params, json))
            return antworten.pop(0)

    monkeypatch.setattr(google.httpx, "AsyncClient", Kunde)
    return gerufen, antworten


async def test_lesen_mit_mehreren_seiten(api):
    gerufen, antworten = api
    antworten += [httpx.Response(200, json={"items": [{"id": "a", "start": {"date": "2026-12-04"}, "end": {"date": "2026-12-05"}}], "nextPageToken": "s2"}),
                  httpx.Response(200, json={"items": [{"id": "b", "status": "cancelled", "start": {}, "end": {}}]})]
    termine = await google.termine("zu", datetime(2026, 12, 1), datetime(2026, 12, 15))
    assert [t["fremd_id"] for t in termine] == ["a"]
    assert gerufen[0][2]["timeMin"] == "2026-12-01T00:00:00+01:00" and gerufen[1][2]["pageToken"] == "s2"


async def test_anlegen_aendern_absagen_mit_einladungen(api):
    gerufen, antworten = api
    antworten += [httpx.Response(200, json={"id": "ev1"}), httpx.Response(200, json={}), httpx.Response(204)]
    assert await google.lege_an("zu", TERMIN) == "ev1"
    await google.aendere("zu", "ev1", TERMIN)
    await google.sage_ab("zu", "ev1")
    assert [(m, a.removeprefix(google.KALENDER), p) for m, a, p, _ in gerufen] == [
        ("POST", "", {"sendUpdates": "all"}), ("PATCH", "/ev1", {"sendUpdates": "all"}), ("DELETE", "/ev1", {"sendUpdates": "all"})]


async def test_fehler(api):
    _, antworten = api
    antworten += [httpx.Response(403, text="insufficient"), httpx.Response(410, text=""), httpx.Response(500, text="kaputt")]
    with pytest.raises(google.OhneSchreibrecht):
        await google.lege_an("zu", TERMIN)
    with pytest.raises(AnbieterFehler, match="nicht mehr"):
        await google.sage_ab("zu", "weg")
    with pytest.raises(AnbieterFehler, match="500"):
        await google.lege_an("zu", TERMIN)
