import asyncio
from datetime import date

from server.anbieter import tuer as anbieter
from server.aufgaben import ablage, erkennen
from server.aufgaben.erkennen import Fund
from server.kern import protokoll

GESPRAECH = [{"role": "user", "content": "Trag ein, dass ich morgen den Steuerberater anrufe."},
             {"role": "assistant", "content": "Trage ich ein."}]


def stand(konto):
    return [(a["titel"], a["status"], a["herkunft"]) for a in ablage.liste(konto)]


def test_gesagtes_gilt_sofort_gehoertes_wird_vorschlag(personen):
    wer = personen["nord_mitarbeiter"]
    zaehler = erkennen.wende_an(wer, [
        Fund(aktion="neu", titel="Steuerberater anrufen", faellig_am="2026-11-27", ausdruecklich=True),
        Fund(aktion="neu", titel="Liste fertig machen", faellig_am="kein Datum"),
        Fund(aktion="neu", titel="Bei Herrn Brandt melden", art="zusage", ausdruecklich=True),
    ])
    assert zaehler == {"neu": 2, "vorschlaege": 1, "erledigt": 0, "uebersprungen": 0}
    assert sorted(stand(wer)) == [("Bei Herrn Brandt melden", "offen", "gesagt"), ("Liste fertig machen", "vorschlag", "nebenbei"),
                                  ("Steuerberater anrufen", "offen", "gesagt")]
    nach_titel = {a["titel"]: a for a in ablage.liste(wer)}
    assert nach_titel["Steuerberater anrufen"]["faellig_am"] == date(2026, 11, 27)
    assert nach_titel["Liste fertig machen"]["faellig_am"] is None          # kaputtes Datum wird nicht geraten
    assert nach_titel["Bei Herrn Brandt melden"]["art"] == "zusage"


def test_aufgabe_fuer_andere_ist_immer_vorschlag_und_nur_fuer_die_leitung(personen):
    mitarbeiter, chef = personen["nord_mitarbeiter"], personen["nord_inhaber"]
    fund = Fund(aktion="neu", titel="Patenmodell ausarbeiten", fuer=str(mitarbeiter["id"]), ausdruecklich=True)
    assert erkennen.wende_an(chef, [fund])["vorschlaege"] == 1
    assert ablage.liste(chef)[0]["fuer_name"] == "mitarbeiter nord" and ablage.liste(mitarbeiter) == []
    an_chef = Fund(aktion="neu", titel="Chef soll das tun", fuer=str(chef["id"]), ausdruecklich=True)
    fremd = Fund(aktion="neu", titel="Andere Firma", fuer=str(personen["sued_inhaber"]["id"]))
    assert erkennen.wende_an(mitarbeiter, [an_chef])["uebersprungen"] == 1
    assert erkennen.wende_an(chef, [fremd, Fund(aktion="neu", titel="  ")])["uebersprungen"] == 2
    unbekannt = Fund(aktion="neu", titel="Tim: Preisliste schicken", fuer="person-tim", ausdruecklich=True)
    assert erkennen.wende_an(mitarbeiter, [unbekannt])["neu"] == 1         # erfundene Kennung: bleibt beim Sprecher
    assert stand(mitarbeiter) == [("Tim: Preisliste schicken", "offen", "gesagt")]


def test_erledigt_nur_bei_eigenen_offenen_aufgaben(personen):
    mitarbeiter, chef = personen["nord_mitarbeiter"], personen["nord_inhaber"]
    meine = ablage.lege_an(mitarbeiter, "Steuerberater anrufen")
    vom_chef = ablage.lege_an(chef, "Aufgabe des Chefs")
    zaehler = erkennen.wende_an(mitarbeiter, [
        Fund(aktion="erledigt", id=str(meine)), Fund(aktion="erledigt", id=str(vom_chef)), Fund(aktion="erledigt", id="erfunden")])
    assert (zaehler["erledigt"], zaehler["uebersprungen"]) == (1, 2)
    assert ablage.liste(mitarbeiter)[0]["status"] == "erledigt" and ablage.liste(chef)[0]["status"] == "offen"


async def test_erkennen_gibt_dem_arbeitskopf_die_lage_und_bucht_die_kosten(personen, monkeypatch):
    chef = personen["nord_inhaber"]
    await asyncio.to_thread(ablage.lege_an, chef, "Vertrag pruefen", None, date(2026, 11, 27))
    gesehen = {}

    async def arbeite(auftrag, daten, form):
        gesehen.update(auftrag=auftrag, daten=daten, form=form)
        return erkennen.Ergebnis(aufgaben=[Fund(aktion="neu", titel="Steuerberater anrufen", ausdruecklich=True)]), {
            "modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 1000, "ausgabe": 100, "cache_gelesen": 0}

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    assert (await erkennen.erkenne(chef, GESPRAECH))["neu"] == 1
    daten = gesehen["daten"]
    assert daten["gespraech"][0] == {"wer": "Sprecher", "text": GESPRAECH[0]["content"]}
    assert daten["heute"]["wochentag"] in erkennen.WOCHENTAGE and len(daten["heute"]["datum"]) == 10
    assert [(a["titel"], a["faellig_am"]) for a in daten["offene_aufgaben"]] == [("Vertrag pruefen", "2026-11-27")]
    assert [p["name"] for p in daten["personen"]] == ["mitarbeiter nord"] and daten["sprecher"] == "inhaber nord"
    assert gesehen["form"] is erkennen.Ergebnis and "Daten" in gesehen["auftrag"]
    eintrag = (await asyncio.to_thread(protokoll.lies, chef))[0]
    assert (eintrag["modul"], eintrag["aktion"]) == ("aufgaben", "erkannt") and eintrag["kosten_mikro"] > 0
    assert eintrag["einzelheiten"]["aenderungen"]["neu"] == 1


async def test_leeres_gespraech_kostet_nichts(personen, monkeypatch):
    async def arbeite(auftrag, daten, form):
        raise AssertionError("darf nicht aufgerufen werden")

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    assert await erkennen.erkenne(personen["nord_inhaber"], [{"role": "assistant", "content": "Hallo"}]) == {}
