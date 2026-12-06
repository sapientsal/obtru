import asyncio

import pytest

from server.anbieter import tuer as anbieter
from server.angebote import abholen, ablage, entwerfen, senden
from server.kern.tuer import firmen_verbindung
from tests.angebote.listen import einzelfahrzeuge, posten

SCHORN = {"name": "Günter Schorn GmbH", "ansprechpartner": "Günter Schorn", "marken": ["Opel"], "max_km": 40000, "max_jahre": 3}
CORSA = {"name": "KW46 Corsa.xlsx", "zusammenfassung": {"kw": 46}, "zeilen": [1],
         "fahrzeuge": [{"marke": "Opel", "modell": "Corsa 75", "stueck": 32, "km": 50000.0, "jahr": 2023, "preis": 7500.0},
                       {"marke": "Opel", "modell": "Corsa 100", "stueck": 44, "km": 18000.0, "jahr": 2025, "preis": 11300.0,
                        "kraftstoff": "Petrol"}]}


def test_fakten_und_vorlage():
    daten = entwerfen.fakten(SCHORN, [CORSA])
    assert daten["listen"] == [{"liste": "KW46 Corsa.xlsx", "kw": 46, "stueck": 44, "modelle": [
        {"marke": "Opel", "modell": "Corsa 100", "stueck": 44, "baujahr": "2025", "km": "18.000", "preis_ab": "11.300", "kraftstoff": "Petrol"}]}]
    mail = entwerfen.vorlage(daten, "Omar Sadek\n2trde")
    assert mail.betreff == "KW 46: 44 Opel für Sie"
    assert mail.text.startswith("Hallo Günter Schorn,\n\ndiese Woche sind passende Fahrzeuge für Ihr Suchprofil (Opel) dabei:")
    assert "- 44× Opel Corsa 100 (EZ 2025, 18.000 km, ab 11.300 €)" in mail.text and mail.text.endswith("Viele Grüße\nOmar Sadek\n2trde")
    assert entwerfen.vorlage({**daten, "ansprechpartner": ""}, "Omar").text.startswith("Guten Tag,")


async def test_ohne_ki_die_vorlage(monkeypatch):
    async def kaputt(*args, **kwargs):
        raise anbieter.AnbieterFehler("weg")

    monkeypatch.setattr(anbieter, "arbeite", kaputt)
    mail, verbrauch = await entwerfen.schreibe(entwerfen.fakten(SCHORN, [CORSA]), "Omar")
    assert verbrauch is None and mail.betreff.startswith("KW 46")


def _haendler(chef, *weitere):
    ablage.ersetze_haendler(chef, [
        {"schluessel": "h/1", "name": "Günter Schorn GmbH", "marken": ["Opel", "Mercedes"], "max_km": None, "max_jahre": None,
         "emails": ["g@schorn.test"], "ansprechpartner": "Günter Schorn", "felder": {}},
        {"schluessel": "h/2", "name": "Ohne Mail GmbH", "marken": ["Opel"], "max_km": None, "max_jahre": None, "emails": [], "felder": {}},
        *weitere])


@pytest.fixture
def ki(monkeypatch):
    aufrufe = []

    async def arbeite(auftrag, daten, form, beilagen=None):
        aufrufe.append(daten)
        return form(betreff=f"Für {daten['haendler']}", text=f"Guten Tag,\n\n{sum(l['stueck'] for l in daten['listen'])} Autos."), {
            "modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 900, "ausgabe": 200, "cache_gelesen": 0}

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    return aufrufe


async def test_ein_entwurf_je_haendler_mit_allen_listen(personen, ki):
    chef = personen["nord_inhaber"]
    await asyncio.to_thread(_haendler, chef)
    await asyncio.to_thread(abholen.nimm_auf, chef, "KW46 Corsa.xlsx", posten(), "hochgeladen")
    assert await entwerfen.erstelle(chef, wuensche_jetzt=["Schreib kürzer"]) == {"status": "geschrieben", "entwuerfe": 1}   # „Ohne Mail“ nicht
    assert ki[0]["wuensche"]["aus_dem_gespraech"] == ["Schreib kürzer"] and "gedaechtnis" in ki[0]["wuensche"]
    mails = await asyncio.to_thread(senden.liste, chef)
    assert [(m["an"], m["betreff"], m["stueck"], m["anhaenge"]) for m in mails] == [("g@schorn.test", "Für Günter Schorn GmbH", 76,
                                                                                    ["KW46 Corsa.xlsx"])]
    assert "Abmelden" not in mails[0]["text"] and mails[0]["ansprechpartner"] == "Günter Schorn"
    assert await entwerfen.erstelle(chef) == {"status": "nichts_neu", "entwuerfe": 0}
    await asyncio.to_thread(abholen.nimm_auf, chef, "KW45 A250e.xlsx", einzelfahrzeuge(), "hochgeladen")   # noch eine passende Liste
    assert (await entwerfen.erstelle(chef))["entwuerfe"] == 1
    mails = await asyncio.to_thread(senden.liste, chef)
    assert len(mails) == 1 and mails[0]["stueck"] == 78 and sorted(mails[0]["anhaenge"]) == ["KW45 A250e.xlsx", "KW46 Corsa.xlsx"]
    with firmen_verbindung(chef["firma_id"]) as verbindung:
        stand = verbindung.execute("SELECT status, mail_id FROM angebot_zuordnungen WHERE haendler_id = (SELECT id FROM angebot_haendler "
                                   "WHERE schluessel = 'h/1')").fetchall()
    assert {z["status"] for z in stand} == {"entwurf"} and {z["mail_id"] for z in stand} == {mails[0]["id"]}
    assert entwerfen.stand(chef)["schritt"] == "1 Entwürfe geschrieben. Sie warten auf dein Ja."


async def test_neu_schreiben_laesst_von_hand_geaenderte_in_ruhe(personen, ki):
    chef = personen["nord_inhaber"]
    await asyncio.to_thread(_haendler, chef, {"schluessel": "h/3", "name": "Opel Zentrum", "marken": ["Opel"], "max_km": None,
                                              "max_jahre": None, "emails": ["o@zentrum.test"], "felder": {}})
    await asyncio.to_thread(ablage.setze_einstellungen, chef, unterschrift="Omar Sadek · 2trde")
    await asyncio.to_thread(abholen.nimm_auf, chef, "KW46 Corsa.xlsx", posten(), "hochgeladen")
    await entwerfen.erstelle(chef)
    assert "unterschrift" not in ki[0] and "Omar Sadek · 2trde" in entwerfen.AUFTRAG.format(absender="x", haendler="y",
                                                                                            unterschrift="Omar Sadek · 2trde")
    mails = {m["haendler_name"]: m for m in await asyncio.to_thread(senden.liste, chef)}
    await asyncio.to_thread(senden.aendere, chef, mails["Opel Zentrum"]["id"], "Von Hand", "Mein Text")
    assert (await entwerfen.erstelle(chef))["status"] == "nichts_neu"
    assert await entwerfen.erstelle(chef, neu_schreiben=True) == {"status": "geschrieben", "entwuerfe": 1}
    mails = {m["haendler_name"]: m for m in await asyncio.to_thread(senden.liste, chef)}
    assert mails["Opel Zentrum"]["betreff"] == "Von Hand" and mails["Opel Zentrum"]["bearbeitet"]
    assert mails["Günter Schorn GmbH"]["betreff"] == "Für Günter Schorn GmbH"
