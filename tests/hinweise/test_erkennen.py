import asyncio
from datetime import date

from server.anbieter import tuer as anbieter
from server.aufgaben import ablage as aufgaben
from server.gedaechtnis import ablage as gedaechtnis
from server.hinweise import ablage, erkennen
from server.hinweise.erkennen import Ergebnis, Hinweis
from server.kern import protokoll

TAG = date(2026, 11, 26)


async def test_ohne_stoff_kein_aufruf_und_keine_kosten(personen, monkeypatch):
    async def arbeite(auftrag, daten, form):
        raise AssertionError("darf nicht aufgerufen werden")

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    assert await erkennen.erzeuge(personen["nord_inhaber"], TAG) == 0


async def test_mitdenken_bekommt_die_lage_und_speichert_die_hinweise(personen, monkeypatch):
    chef = personen["nord_inhaber"]
    await asyncio.to_thread(gedaechtnis.lege_an, chef, "ich", "vorhaben", "Du führst gerade das CRM ein.", "gesagt")
    await asyncio.to_thread(aufgaben.lege_an, chef, "Bei WOBCOM nachfassen", None, None, "zusage")
    await asyncio.to_thread(ablage.ersetze, chef, date(2026, 11, 25), [{"art": "fokus", "titel": "Alter Hinweis", "text": "x"}])
    await asyncio.to_thread(ablage.raeume_weg, chef, (await asyncio.to_thread(ablage.liste, chef))[0]["id"])
    gesehen = {}

    async def arbeite(auftrag, daten, form):
        gesehen.update(auftrag=auftrag, daten=daten, form=form)
        return Ergebnis(hinweise=[Hinweis(art="wartet", titel="Zusage wartet", text="Du wolltest bei WOBCOM nachfassen.")]), {
            "modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 1000, "ausgabe": 100, "cache_gelesen": 0}

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    assert await erkennen.erzeuge(chef, TAG) == 1
    daten = gesehen["daten"]
    assert daten["heute"] == {"datum": "2026-11-26", "wochentag": "Donnerstag"}
    assert daten["gedaechtnis"][0]["art"] == "vorhaben" and daten["aufgaben_und_zusagen"][0]["art"] == "zusage"
    assert daten["zuletzt_weggeraeumt"] == ["Alter Hinweis"] and daten["wartet_auf_sein_ja"] == []
    assert "rechte Hand von inhaber nord" in gesehen["auftrag"] and gesehen["form"] is Ergebnis
    assert [h["titel"] for h in await asyncio.to_thread(ablage.liste, chef)] == ["Zusage wartet"]
    eintrag = (await asyncio.to_thread(protokoll.lies, chef))[0]
    assert (eintrag["modul"], eintrag["aktion"]) == ("hinweise", "mitgedacht") and eintrag["kosten_mikro"] > 0
    assert isinstance(erkennen.heute(), date)
