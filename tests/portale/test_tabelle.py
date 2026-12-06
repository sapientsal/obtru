import asyncio

import pytest

from server.kern import tresor
from server.portale import ablauf, tabelle
from server.portale.browser import PortalFehler

HUBSPOT = ablauf.PORTALE["hubspot"]


@pytest.fixture
def verbunden(personen, portal, monkeypatch):
    monkeypatch.setenv("OBTRU_TRESOR_SCHLUESSEL", tresor.neuer_schluessel())
    monkeypatch.setattr(ablauf, "pruefe_adresse", lambda adresse: adresse)
    monkeypatch.setattr(tabelle, "PAUSE_SEKUNDEN", 0.05)
    chef = personen["nord_inhaber"]
    asyncio.run(ablauf.verbinde(chef, HUBSPOT, f"{portal.adresse}/login", "omar@2trde.test", "richtig"))
    return chef


async def test_liest_alle_seiten_und_jede_zeile(verbunden, portal):
    schritte = []
    ergebnis = await tabelle.lies_tabelle(verbunden, "hubspot", f"{portal.adresse}/firma/123456/deals", "buynow – omar", True, schritte.append)
    assert ergebnis["koepfe"][1:3] == ["Deal-Name", "BuyNow Meta Filter - Make"]
    namen = [z["zellen"][1] for z in ergebnis["zeilen"]]
    assert len(namen) == 7 and namen[0] == "Autocenter König & Partner" and namen[-1] == "W. + K. Automobil Handel"   # alle drei Seiten
    assert "haendler6@autohaus6.test" in ergebnis["zeilen"][6]["details"]
    assert any(s.startswith("Lese Seite 3") for s in schritte) and any(s.startswith("Öffne Zeile 7") for s in schritte)


async def test_unbekannter_reiter_und_fremde_adresse(verbunden, portal):
    with pytest.raises(PortalFehler, match="Reiter „Gibt es nicht“"):
        await tabelle.lies_tabelle(verbunden, "hubspot", f"{portal.adresse}/firma/123456/deals", "Gibt es nicht")
    with pytest.raises(PortalFehler, match="gehört nicht"):
        await tabelle.lies_tabelle(verbunden, "hubspot", "https://example.org/deals")


def test_gleiche_reiter():
    assert tabelle.gleich("Buynow - Omar", " buynow – OMAR ") and not tabelle.gleich("Buynow - Omar", "Alle Deals")
