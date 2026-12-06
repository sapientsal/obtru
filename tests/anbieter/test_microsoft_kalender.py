import httpx
import pytest

from server.anbieter import microsoft_kalender as kalender
from server.anbieter.form import AnbieterFehler

TERMIN = {"titel": "Preisliste mit Tim", "beginn": "2026-12-04T10:00:00", "ende": "2026-12-04T11:00:00", "ganztag": False,
          "ort": "Büro", "teilnehmer": ["tim@unfold.test"], "notiz": "Mitbringen: Liste"}


def test_als_ereignis():
    ereignis = kalender.als_ereignis(TERMIN)
    assert ereignis["start"] == {"dateTime": "2026-12-04T10:00:00", "timeZone": "Europe/Berlin"}
    assert ereignis["attendees"] == [{"emailAddress": {"address": "tim@unfold.test"}, "type": "required"}]
    assert ereignis["body"] == {"contentType": "text", "content": "Mitbringen: Liste"} and ereignis["location"] == {"displayName": "Büro"}
    ganz = kalender.als_ereignis({**TERMIN, "ganztag": True, "ende": "2026-12-05T00:00:00", "notiz": ""})
    assert ganz["isAllDay"] and ganz["start"]["dateTime"] == "2026-12-04T00:00:00" and "body" not in ganz


@pytest.fixture
def graph(monkeypatch):
    gerufen, antworten = [], []

    class Kunde:
        def __init__(self, **k):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def request(self, methode, adresse, json=None, headers=None):
            gerufen.append((methode, adresse, json))
            return antworten.pop(0)

    monkeypatch.setattr(kalender.httpx, "AsyncClient", Kunde)
    return gerufen, antworten


async def test_anlegen_aendern_absagen(graph):
    gerufen, antworten = graph
    antworten += [httpx.Response(201, json={"id": "ev1"}), httpx.Response(200, json={}), httpx.Response(204)]
    assert await kalender.lege_an("zu", TERMIN) == "ev1"
    await kalender.aendere("zu", "ev1", TERMIN)
    await kalender.sage_ab("zu", "ev1")
    assert [(m, a.removeprefix(kalender.GRAPH)) for m, a, _ in gerufen] == [("POST", "/me/events"), ("PATCH", "/me/events/ev1"),
                                                                           ("DELETE", "/me/events/ev1")]


async def test_ohne_schreibrecht_und_fehler(graph):
    _, antworten = graph
    antworten += [httpx.Response(403, text="denied"), httpx.Response(404, text=""), httpx.Response(500, text="kaputt")]
    with pytest.raises(kalender.OhneSchreibrecht):
        await kalender.lege_an("zu", TERMIN)
    with pytest.raises(AnbieterFehler, match="nicht mehr"):
        await kalender.sage_ab("zu", "weg")
    with pytest.raises(AnbieterFehler, match="500"):
        await kalender.lege_an("zu", TERMIN)
