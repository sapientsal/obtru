import asyncio

import pytest

from server.anbieter import tuer as anbieter
from server.anbindungen import tuer as anbindungen
from server.anbindungen import verbindung
from server.kern import protokoll, tresor
from server.post import ablage, abruf
from server.post.bewerten import Bewertung, Ergebnis
from tests.post.hilfe import mail, termin


@pytest.fixture
def postfach(personen, monkeypatch):
    monkeypatch.setenv("OBTRU_TRESOR_SCHLUESSEL", tresor.neuer_schluessel())
    teile = {"eingang": [mail("m1", offen=False), mail("m2", hat_anhaenge=True)], "gesendet": [mail("s1", "gesendet")], "seit": [], "bewertet": [],
             "termine": [termin("t1", "2026-11-27T10:00:00", "2026-11-27T11:00:00")], "zugang": "zu"}

    async def outlook_zugang(konto):
        return teile["zugang"]

    async def mails(zugang, ordner, seit, hoechstens):
        teile["seit"].append(seit)
        if teile.get("kaputt"):
            raise anbieter.AnbieterFehler("Microsoft 503")
        return [dict(m) for m in teile[ordner]]

    async def termine(zugang, von, bis):
        return teile["termine"]

    async def anhaenge(zugang, fremd_id):
        teile.setdefault("anhang_abgefragt", []).append(fremd_id)
        return [{"fremd_id": "a1", "name": "Einwilligung.pdf", "typ": "application/pdf", "groesse": 57000}]

    async def arbeite(auftrag, daten, form):
        teile["bewertet"].append([m["betreff"] for m in daten["mails"]])
        return Ergebnis(mails=[Bewertung(nr=m["nr"], zusammenfassung="Kurz.", art="persoenlich", antwort_offen=True) for m in daten["mails"]]), {
            "modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 1000, "ausgabe": 100, "cache_gelesen": 0}

    monkeypatch.setattr(anbindungen, "outlook_zugang", outlook_zugang)
    monkeypatch.setattr(anbieter.microsoft, "mails", mails)
    monkeypatch.setattr(anbieter.microsoft, "termine", termine)
    monkeypatch.setattr(anbieter.microsoft, "anhaenge", anhaenge)
    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    abruf._nachgetragen.clear()
    verbindung.speichere(personen["nord_inhaber"], "outlook", "Salem", "salem@unfold.test", {"zugang": "zu", "erneuerung": "er", "laeuft_ab": 2e9})
    return teile


async def test_erster_abruf_schaut_zurueck_bewertet_und_speichert(personen, postfach):
    chef = personen["nord_inhaber"]
    assert await abruf.rufe_ab(chef) == {"mails": 3, "termine": 1}
    assert len(postfach["bewertet"]) == 1 and len(postfach["bewertet"][0]) == 3
    assert postfach["anhang_abgefragt"][0] == "m2" and set(postfach["anhang_abgefragt"]) == {"m2"}   # nur Mails mit Anhängen
    zeile = next(m for m in await asyncio.to_thread(ablage.warten_auf_mich, chef) if m["betreff"] == "Betreff m2")
    assert zeile["anhaenge"] == [{"fremd_id": "a1", "name": "Einwilligung.pdf", "typ": "application/pdf", "groesse": 57000}]
    assert {m["betreff"] for m in await asyncio.to_thread(ablage.warten_auf_mich, chef)} == {"Betreff m1", "Betreff m2"}
    stand = (await asyncio.to_thread(verbindung.stand, chef))["outlook"]
    assert stand["zuletzt_abgerufen_am"] is not None and stand["status"] == "verbunden"
    eintrag = (await asyncio.to_thread(protokoll.lies, chef))[0]
    assert (eintrag["modul"], eintrag["aktion"]) == ("post", "abgerufen") and eintrag["einzelheiten"]["mails"] == 3 and eintrag["kosten_mikro"] > 0
    # Der zweite Abruf fragt nur noch ab der neuesten Mail und bewertet nichts doppelt.
    postfach["eingang"].append(mail("m3"))
    assert await abruf.rufe_ab(chef) == {"mails": 1, "termine": 1}
    assert postfach["bewertet"][1] == ["Betreff m3"] and postfach["seit"][3] > postfach["seit"][0]   # [2] war das einmalige Nachtragen
    assert await abruf.rufe_ab(chef) == {"mails": 0, "termine": 1} and len(postfach["bewertet"]) == 2      # nichts Neues: kein Aufruf


async def test_ohne_postfach_geschieht_nichts_und_fehler_steht_an_der_verbindung(personen, postfach):
    chef = personen["nord_inhaber"]
    postfach["zugang"] = None
    assert await abruf.rufe_ab(chef) is None and postfach["seit"] == []
    postfach["zugang"], postfach["kaputt"] = "zu", True
    with pytest.raises(anbieter.AnbieterFehler):
        await abruf.rufe_ab(chef)
    stand = (await asyncio.to_thread(verbindung.stand, chef))["outlook"]
    assert stand["status"] == "fehler" and "503" in stand["fehler"]
    postfach["kaputt"] = False
    assert (await abruf.rufe_ab(chef))["mails"] == 3                      # der nächste Lauf räumt den Fehler weg
    assert (await asyncio.to_thread(verbindung.stand, chef))["outlook"]["status"] == "verbunden"


async def test_abruf_nach_dem_verbinden_laeuft_im_hintergrund(personen, postfach):
    chef = personen["nord_inhaber"]
    abruf.starte_abruf({"id": chef["id"], "firma_id": chef["firma_id"]})
    await asyncio.gather(*list(abruf._hintergrund))
    assert len(await asyncio.to_thread(ablage.bekannte, chef, ["m1", "m2", "s1"])) == 3


async def test_anhaenge_aelterer_mails_werden_einmal_nachgetragen(personen, postfach):
    chef = personen["nord_inhaber"]
    abruf._nachgetragen.clear()
    await asyncio.to_thread(ablage.speichere_mails, chef, [mail("m2", vor_tagen=1, offen=True)])  # schon da, aber ohne Anhänge
    await abruf.rufe_ab(chef)
    zeile = next(m for m in await asyncio.to_thread(ablage.warten_auf_mich, chef) if m["betreff"] == "Betreff m2")
    assert zeile["anhaenge"][0]["name"] == "Einwilligung.pdf" and chef["id"] in abruf._nachgetragen
    abgefragt = len(postfach["anhang_abgefragt"])
    await abruf.rufe_ab(chef)
    assert len(postfach["anhang_abgefragt"]) == abgefragt                                      # nur einmal
