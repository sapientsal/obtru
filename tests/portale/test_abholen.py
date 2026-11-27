import asyncio

import pytest

from server.anbindungen import verbindung
from server.kern import protokoll, tresor
from server.portale import ablage, ablauf, abholen

CRM = ablauf.PORTALE["crm"]
ZUSTAND = {"cookies": [{"name": "sitzung", "value": "ok", "domain": "localhost", "path": "/"}], "origins": []}


@pytest.fixture
def chef(personen, monkeypatch):
    monkeypatch.setenv("OBTRU_TRESOR_SCHLUESSEL", tresor.neuer_schluessel())
    monkeypatch.setattr(abholen, "PAUSE_SEKUNDEN", 0)
    return personen["nord_inhaber"]


async def test_noch_nie_kennengelernt_dann_erst_erkunden(chef, portal, monkeypatch):
    gestartet = []
    monkeypatch.setattr(ablauf, "starte_erkunden", lambda konto, p: gestartet.append(p.id) or True)
    await asyncio.to_thread(verbindung.speichere, chef, CRM.adapter, "CRM", "s@u.test",
                            {"anmelde_adresse": f"{portal.adresse}/login", "adresse": f"{portal.adresse}/start", "zustand": ZUSTAND})
    assert await abholen.hole_ab(chef) == {"crm": 0} and gestartet == ["crm"] and portal.besucht == []


async def test_holt_startseite_und_gelernte_seiten(chef, portal):
    assert await abholen.hole_ab(chef) == {}                                       # nichts verbunden
    await asyncio.to_thread(verbindung.speichere, chef, CRM.adapter, "CRM", "s@u.test",
                            {"anmelde_adresse": f"{portal.adresse}/login", "adresse": f"{portal.adresse}/start", "zustand": ZUSTAND})
    await asyncio.to_thread(ablage.merke_seite, chef, "crm", f"{portal.adresse}/statistik", "Statistik", "Verträge pro Tag", "x", None, True)
    await asyncio.to_thread(ablage.merke_seite, chef, "crm", f"{portal.adresse}/kunden", "Kunden", "Kundenliste", "x", None, False)
    assert await abholen.hole_ab(chef) == {"crm": 2}                              # Startseite und die wichtige Seite, nicht die Kunden
    staende = await asyncio.to_thread(ablage.staende, chef, "crm")
    assert {s["titel"] for s in staende} == {"Übersicht", "Statistik"} and "Verträge gestern: 12" in str(staende)
    assert portal.besucht.count("/statistik") == 1 and "/abmelden" not in portal.besucht
    assert (await asyncio.to_thread(verbindung.stand, chef))[CRM.adapter]["zuletzt_abgerufen_am"] is not None
    assert any(e["aktion"] == "abgeholt" for e in await asyncio.to_thread(protokoll.lies, chef))
    assert await asyncio.to_thread(ablage.staende, chef, "accountable") == []


async def test_abgelaufene_anmeldung_wird_gemeldet(chef, portal):
    await asyncio.to_thread(verbindung.speichere, chef, CRM.adapter, "CRM", "s@u.test",
                            {"anmelde_adresse": f"{portal.adresse}/login", "adresse": f"{portal.adresse}/start", "zustand": None})
    await asyncio.to_thread(ablage.merke_seite, chef, "crm", f"{portal.adresse}/statistik", "Statistik", "Verträge pro Tag", "x", None, True)
    assert await abholen.hole_ab(chef) == {"crm": 0}
    stand = (await asyncio.to_thread(verbindung.stand, chef))[CRM.adapter]
    assert stand["status"] == "fehler" and "neu sehen" in stand["fehler"]
    assert await asyncio.to_thread(ablage.staende, chef, "crm") == []


def test_alte_staende_zaehlen_nicht(personen):
    chef = personen["nord_inhaber"]
    ablage.speichere_stand(chef, "crm", "https://crm/statistik", "Statistik", "Verträge gestern: 12")
    assert len(ablage.staende(chef, "crm")) == 1 and ablage.staende(personen["nord_mitarbeiter"], "crm") == []
    assert ablage.staende(chef, "crm", hoechstens_stunden=0) == []
    ablage.vergiss_alles(chef, "crm")
    assert ablage.staende(chef, "crm") == []
