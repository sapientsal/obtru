import asyncio
from datetime import date

from server.anbieter import tuer as anbieter
from server.kern import protokoll
from server.meetings import ablage, sortieren
from server.meetings.sortieren import Ergebnis, Punkt


def test_bereinigen_laesst_erfundenes_weg(personen):
    kennung = str(personen["nord_mitarbeiter"]["id"])
    sauber = sortieren.bereinige([
        Punkt(art="aufgabe", text="Preisliste schicken", fuer=kennung, fuer_name="Tim", faellig_am="2026-11-27"),
        Punkt(art="zusage", text="Auswertung schicken", fuer="erfunden", fuer_name=" Frau Petersen ", faellig_am="bald"),
        Punkt(art="entscheidung", text="Erst die Daten.", fuer=kennung, fuer_name="Tim", faellig_am="2026-11-27"),
    ], {kennung: "mitarbeiter nord"})
    assert (sauber[0]["fuer"], sauber[0]["fuer_name"], sauber[0]["faellig_am"]) == (personen["nord_mitarbeiter"]["id"], "", date(2026, 11, 27))
    assert (sauber[1]["fuer"], sauber[1]["fuer_name"], sauber[1]["faellig_am"]) == (None, "Frau Petersen", None)
    assert (sauber[2]["fuer"], sauber[2]["fuer_name"], sauber[2]["faellig_am"]) == (None, "", None)   # Entscheidungen haben keine Person


async def test_sortieren_gibt_dem_arbeitskopf_die_lage_und_legt_bereit(personen, monkeypatch):
    chef, mitarbeiter = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    mitschrift = [{"wer": "inhaber nord", "text": "Der Mitarbeiter schickt bis Freitag die Preisliste."}]
    nummer = await asyncio.to_thread(ablage.lege_an, chef, "nacherzaehlt", mitschrift)
    gesehen = {}

    async def arbeite(auftrag, daten, form):
        gesehen.update(auftrag=auftrag, daten=daten, form=form)
        return Ergebnis(titel="Jour fixe", punkte=[Punkt(art="aufgabe", text="Preisliste schicken", fuer=str(mitarbeiter["id"]))]), {
            "modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 1000, "ausgabe": 100, "cache_gelesen": 0}

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    assert await sortieren.sortiere(chef, nummer) == 1
    daten = gesehen["daten"]
    assert (daten["art"], daten["mitschrift"], daten["besitzer"]) == ("nacherzaehlt", mitschrift, "inhaber nord")
    assert daten["personen"] == [{"id": str(mitarbeiter["id"]), "name": "mitarbeiter nord"}]
    assert daten["heute"]["wochentag"] in sortieren.WOCHENTAGE and "Daten" in gesehen["auftrag"]
    meeting = await asyncio.to_thread(ablage.hole, chef, nummer)
    assert (meeting["status"], meeting["titel"], meeting["punkte"][0]["person"]) == ("bereit", "Jour fixe", "mitarbeiter nord")
    eintrag = (await asyncio.to_thread(protokoll.lies, chef))[0]
    assert (eintrag["modul"], eintrag["aktion"]) == ("meetings", "sortiert") and eintrag["kosten_mikro"] > 0
    assert await sortieren.sortiere(chef, nummer) == 0                    # schon sortiert: kein zweiter Aufruf
