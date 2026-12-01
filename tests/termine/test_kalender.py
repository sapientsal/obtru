from datetime import datetime

import pytest

from server.post import ablage as post
from server.termine import ablage, kalender
from tests.post.hilfe import termin
from tests.termine.conftest import wunsch


def test_ohne_verbindung_eine_datei(personen):
    assert kalender.welcher(personen["nord_inhaber"]) == "datei"


def test_kommende_und_ueberschneidungen(personen):
    chef = personen["nord_inhaber"]
    post.ersetze_termine(chef, [termin("ev1", "2026-12-04T10:30:00", "2026-12-04T11:30:00", "Jour fixe"),
                                termin("ev2", "2026-12-04T11:00:00", "2026-12-04T12:00:00", "Danach"),
                                termin("ev3", "2026-12-04T00:00:00", "2026-12-05T00:00:00", "Messe", ganztag=True)])
    assert [t["titel"] for t in kalender.ueberschneidungen(chef, wunsch())] == ["Jour fixe"]
    assert kalender.ueberschneidungen(chef, wunsch(aktion="aendern", bezug_fremd_id="ev1")) == []         # der eigene Termin zählt nicht
    assert kalender.ueberschneidungen(chef, wunsch(aktion="absagen")) == []
    kommende = kalender.kommende(chef, datetime(2026, 12, 3, 8, 0))
    assert [(k["id"], k["fremd_id"], k["beginn"]) for k in kommende][:1] == [("t0", "ev3", "2026-12-04T00:00")]


async def test_eintragen_nach_aktion(personen, outlook):
    chef = personen["nord_inhaber"]
    neu = ablage.lege_an(chef, wunsch(), "outlook", [])
    assert await kalender.fuehre_aus(chef, neu["id"]) == {"aktion": "anlegen", "titel": "Preisliste mit Tim", "kalender": "outlook"}
    gesendet = outlook["gerufen"][0][1]
    assert gesendet["beginn"] == "2026-12-04T10:00:00" and gesendet["teilnehmer"] == ["tim@unfold.test"]
    assert ablage.hole(chef, neu["id"])["fremd_id"] == "ev1"
    weg = ablage.lege_an(chef, wunsch(aktion="absagen", bezug_fremd_id="ev7"), "outlook", [])
    await kalender.fuehre_aus(chef, weg["id"])
    assert outlook["gerufen"][-1] == ("absagen", "ev7")
    with pytest.raises(ValueError, match="schon erledigt"):
        await kalender.fuehre_aus(chef, weg["id"])


async def test_fehler_bleibt_am_vorschlag_und_datei_wird_nie_eingetragen(personen, outlook):
    chef = personen["nord_inhaber"]
    v = ablage.lege_an(chef, wunsch(), "outlook", [])
    outlook["kaputt"] = True
    with pytest.raises(Exception, match="503"):
        await kalender.fuehre_aus(chef, v["id"])
    assert ablage.hole(chef, v["id"])["status"] == "fehler"
    datei = ablage.lege_an(chef, wunsch(), "datei", [])
    with pytest.raises(ValueError, match="Datei"):
        await kalender.fuehre_aus(chef, datei["id"])


async def test_google_kalender_traegt_genauso_ein(personen, monkeypatch):
    from server.anbieter import tuer as anbieter
    from server.anbindungen import tuer as anbindungen

    chef, gerufen = personen["nord_inhaber"], []

    async def zugang(konto, fach=""):
        return "zu"

    async def lege_an(z, termin):
        gerufen.append(termin["titel"])
        return "g1"

    monkeypatch.setattr(anbindungen, "verbindungen", lambda konto: {"google_kalender": {"status": "verbunden"}})
    monkeypatch.setattr(anbindungen, "google_kalender_zugang", zugang)
    monkeypatch.setattr(anbieter.google_kalender, "lege_an", lege_an)
    assert kalender.welcher(chef) == "google"
    v = ablage.lege_an(chef, wunsch(), "google", [])
    assert (await kalender.fuehre_aus(chef, v["id"]))["kalender"] == "google" and gerufen == ["Preisliste mit Tim"]
    assert ablage.hole(chef, v["id"])["fremd_id"] == "g1"
