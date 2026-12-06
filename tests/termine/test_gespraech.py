import asyncio
from datetime import datetime

from server.freigaben import ablage as freigaben_ablage
from server.termine import ablage, gespraech, verstehen
from tests.termine.conftest import wunsch


def test_wann_und_satz():
    v = {**wunsch(), "kalender": "outlook", "ueberschneidungen": [{"titel": "Jour fixe", "beginn": "2026-12-04T10:30"}]}
    assert gespraech.wann(v) == "Freitag, 4.12., 10:00 bis 11:00 Uhr"
    assert gespraech.satz(v, ["Petra"]) == ("Neuer Termin: Preisliste mit Tim, Freitag, 4.12., 10:00 bis 11:00 Uhr. Einladung an tim@unfold.test. "
                                            "Für Petra habe ich keine Adresse, er bekommt keine Einladung. Achtung, das überschneidet sich mit "
                                            "„Jour fixe“ um 10:30. Tippe auf Ja, dann trage ich ihn ein.")
    assert gespraech.satz({**v, "kalender": "datei", "teilnehmer": [], "ueberschneidungen": []}, []).endswith("als Datei für deinen Kalender bereit.")


def test_nur_der_feste_satz_loest_aus():
    assert gespraech.ANLEGEN.match("Ich lege dir den Termin hin.") and not gespraech.ANLEGEN.match("Soll ich dir den Termin hinlegen?")


async def test_vorschlag_mit_freigabe_und_rueckfrage(personen, outlook, monkeypatch):
    chef = personen["nord_inhaber"]
    antworten = [((None, "Um wie viel Uhr?"), {}), ((wunsch(), ""), {})]

    async def verstehe(gesagt, kommende, kontakte, jetzt, lektionen=None):
        return antworten.pop(0)

    monkeypatch.setattr(verstehen, "verstehe", verstehe)
    gesagt, gezeigt = [], []
    assert await gespraech.schlage_vor(chef, ["Termin mit Tim"], gesagt.append, gezeigt.append) is None
    assert gesagt == ["Um wie viel Uhr?"]
    v = await gespraech.schlage_vor(chef, ["Freitag 10 Uhr"], gesagt.append, gezeigt.append)
    assert gesagt[-1].startswith("Neuer Termin: Preisliste mit Tim") and gezeigt == [{"art": "termin", "vorschlag": str(v["id"])}]
    offen = await asyncio.to_thread(freigaben_ablage.liste, chef)
    assert [(f["werkzeug"], f["titel"]) for f in offen] == [
        ("termin_eintragen", "Termin eintragen: „Preisliste mit Tim“, Freitag, 4.12., 10:00 bis 11:00 Uhr, Einladung an tim@unfold.test")]
    assert ablage.hole(chef, v["id"])["freigabe_id"] == offen[0]["id"]
    assert "wartet auf ihr Ja: Neuer Termin „Preisliste mit Tim“" in await asyncio.to_thread(gespraech.als_text, chef)
    assert outlook["gerufen"] == []                                    # vorgeschlagen heißt noch nicht eingetragen


async def test_ohne_kalender_nur_neue_termine_als_datei(personen, monkeypatch):
    chef = personen["nord_inhaber"]

    async def verstehe(gesagt, kommende, kontakte, jetzt, lektionen=None):
        return (wunsch(aktion="absagen", bezug_fremd_id="ev1"), ""), {}

    monkeypatch.setattr(verstehen, "verstehe", verstehe)
    gesagt = []
    assert await gespraech.schlage_vor(chef, ["Sag ab"], gesagt.append, lambda m: None) is None
    assert "nicht ändern" in gesagt[0]
    assert "keinen Kalender verbunden" in gespraech.als_text(chef)


async def test_anderer_bereich_legt_einen_termin_vor(personen, outlook):
    chef = personen["nord_inhaber"]
    v = await gespraech.lege_vor(chef, "Rückruf  Herr Brandt", datetime(2026, 12, 7, 15, 0, 30), 5, "Aus dem Anruf.")
    assert (v["titel"], v["beginn"], v["ende"], v["kalender"], v["teilnehmer"]) == ("Rückruf Herr Brandt", datetime(2026, 12, 7, 15, 0), datetime(2026, 12, 7, 15, 15), "outlook", [])
    offen = await asyncio.to_thread(freigaben_ablage.liste, chef)
    assert [f["titel"] for f in offen] == ["Termin eintragen: „Rückruf Herr Brandt“, Montag, 7.12., 15:00 bis 15:15 Uhr"] and outlook["gerufen"] == []


async def test_ohne_kalender_liegt_er_als_datei_bereit(personen, mit_vorlage):
    chef = personen["nord_inhaber"]
    v = await gespraech.lege_vor(chef, "Rückruf", datetime(2026, 12, 7, 15, 0))
    assert v["kalender"] == "datei" and await asyncio.to_thread(freigaben_ablage.liste, chef) == []
