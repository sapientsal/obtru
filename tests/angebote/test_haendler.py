import asyncio
import glob
import os

import pytest

from server.angebote import ablage, haendler
from server.kern import protokoll, tresor
from server.portale import ablauf, tabelle
from tests.portale.testportal import Portal

KOEPFE = ["", "Deal-Name", "Priorität", "BuyNow Meta Filter - Make", "BuyNow Meta Filter - Max KM", "BuyNow Meta Filter - Max Years"]


def test_eine_zeile_wird_ein_haendler():
    zeile = {"zellen": ["", "Günter Schorn GmbH - Buyer", "--", "Ford, Opel", "50.000", "3"], "link": "https://app.hubspot.com/x/1",
             "details": "Deal-Inhaber omar.sadek@2trde.com · Kontakt g.schorn@schorn-auto.de, Kopie an kollege@2trde.com, info@hubspot.com"}
    h = haendler.deute(KOEPFE, zeile, {"omar.sadek@2trde.com"})
    assert (h["name"], h["marken"], h["max_km"], h["max_jahre"]) == ("Günter Schorn GmbH", ["Ford", "Opel"], 50000, 3)
    assert h["emails"] == ["g.schorn@schorn-auto.de"] and h["schluessel"] == "https://app.hubspot.com/x/1"
    leer = haendler.deute(KOEPFE, {"zellen": ["", "Autocenter König", "Niedrig", "Volvo", "--", "--"], "link": ""}, set())
    assert (leer["max_km"], leer["max_jahre"], leer["emails"], leer["schluessel"]) == (None, None, [], "Autocenter König")
    assert haendler.deute(KOEPFE, {"zellen": ["", "", "", "", "", ""], "link": ""}, set()) is None


@pytest.fixture
def portal(monkeypatch):
    browser = sorted(glob.glob("/opt/pw-browsers/chromium-*/chrome-linux*/chrome"))
    if browser and not os.environ.get("OBTRU_CHROMIUM"):
        monkeypatch.setenv("OBTRU_CHROMIUM", browser[-1])
    nachbau = Portal()
    yield nachbau
    nachbau.schliesse()


async def test_liest_die_haendler_aus_der_ansicht(personen, portal, monkeypatch):
    monkeypatch.setenv("OBTRU_TRESOR_SCHLUESSEL", tresor.neuer_schluessel())
    monkeypatch.setattr(ablauf, "pruefe_adresse", lambda adresse: adresse)
    monkeypatch.setattr(tabelle, "PAUSE_SEKUNDEN", 0.05)
    chef = personen["nord_inhaber"]
    assert (await haendler.lies(chef))["status"] == "nicht_eingestellt"
    await asyncio.to_thread(ablage.setze_einstellungen, chef, haendler_ansicht="Buynow - Omar",
                            haendler_adresse=f"{portal.adresse}/firma/123456/deals")
    assert (await haendler.lies(chef))["status"] == "nicht_verbunden"
    await ablauf.verbinde(chef, ablauf.PORTALE["hubspot"], f"{portal.adresse}/login", "omar@2trde.test", "richtig")
    assert (await haendler.lies(chef)) == {"status": "gelesen", "haendler": 7}
    alle = await asyncio.to_thread(ablage.haendler, chef)
    schorn = next(h for h in alle if h["name"] == "Günter Schorn GmbH")
    assert (schorn["marken"], schorn["max_km"], schorn["max_jahre"], schorn["emails"]) == (["Ford"], 50000, 3, ["haendler1@autohaus1.test"])
    assert haendler.stand(chef)["schritt"] == "7 Händler gelesen, 7 mit E-Mail-Adresse, 7 mit Marken."
    assert (await asyncio.to_thread(ablage.einstellungen, chef))["haendler_gelesen_am"] is not None
    assert any(e["aktion"] == "haendler_gelesen" for e in await asyncio.to_thread(protokoll.lies, chef))
    HAENDLER = __import__("tests.portale.testportal", fromlist=["HAENDLER"]).HAENDLER
    gekuerzt = HAENDLER[:]
    HAENDLER[:] = gekuerzt[:4]                                    # drei stehen nicht mehr in der Ansicht
    try:
        await haendler.lies(chef)
    finally:
        HAENDLER[:] = gekuerzt
    assert len(await asyncio.to_thread(ablage.haendler, chef)) == 4


def test_ansprechpartner_aus_adresse_und_deal():
    assert haendler.ansprechpartner("jan.lehner@allcars-eu.de", "Kontakte (1) Jan Lehner") == "Jan Lehner"
    assert haendler.ansprechpartner("michael.koehler@auto-koehler.de", "Michael Köhler · Einkauf") == "Michael Köhler"
    assert haendler.ansprechpartner("f.amengen@stiglmayr.de", "Florian Amengen") == "Florian Amengen"
    assert haendler.ansprechpartner("amir.mowahed@jochem.de", "AMIR MOWAHED") == "Amir Mowahed"
    assert haendler.ansprechpartner("norayr.panosyan@rk-autowelt.de", "") == "Norayr Panosyan"
    for ohne in ("verkauf@wk-kamen.de", "f.amengen@stiglmayr.de", "info2@x.de", "kontakt@x.de", "mueller@x.de"):
        assert haendler.ansprechpartner(ohne, "nichts") == ""
