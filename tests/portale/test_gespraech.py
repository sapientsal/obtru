import asyncio

import pytest

from server.anbieter import tuer as anbieter
from server.anbindungen import verbindung
from server.kern import tresor
from server.portale import ablage, ablauf, gespraech
from tests.portale.hilfe import kopf

CRM, ACCOUNTABLE = ablauf.PORTALE["crm"], ablauf.PORTALE["accountable"]


def test_erkennt_die_ankuendigung():
    beide = [ACCOUNTABLE, CRM]
    assert gespraech.portal_aus("Schaue ich im CRM nach. Einen Moment.", beide) is CRM
    assert gespraech.portal_aus("„Schau ich in Accountable nach.“", beide) is ACCOUNTABLE
    assert gespraech.portal_aus("Schaue ich in der Buchhaltung nach.", beide) is ACCOUNTABLE
    for satz in ("Ich schaue im CRM nach.", "Ich sehe gleich im CRM nach.", "Sehe ich im CRM nach.", "Ich schaue mal kurz im CRM nach, das dauert einen Moment."):
        assert gespraech.portal_aus(satz, beide) is CRM, satz                                # Gespräch vom 06.12.2026: andere Wortfolge
    assert gespraech.portal_aus("Ich schaue nicht im CRM nach.", beide) is None and gespraech.portal_aus("Soll ich im CRM nachschauen?", beide) is None
    assert gespraech.portal_aus("Schaue ich im System nach.", [CRM]) is CRM                # nur eins verbunden: das
    assert gespraech.portal_aus("Schaue ich im System nach.", beide) is None
    assert gespraech.portal_aus("Zwölf Verträge. Ich schaue nach, ob …", beide) is None    # nur am Anfang
    assert gespraech.portal_aus("Schaue ich im CRM nach.", []) is None


@pytest.fixture
def verbunden(personen, portal, monkeypatch):
    monkeypatch.setenv("OBTRU_TRESOR_SCHLUESSEL", tresor.neuer_schluessel())
    monkeypatch.setattr(anbieter, "arbeite", kopf([]))
    chef = personen["nord_inhaber"]
    assert gespraech.als_text(chef) == ""
    return chef


async def test_fragt_im_hintergrund_und_spricht_die_antwort(verbunden, portal):
    chef = verbunden
    zustand = {"cookies": [{"name": "sitzung", "value": "ok", "domain": "localhost", "path": "/"}], "origins": []}
    await asyncio.to_thread(verbindung.speichere, chef, CRM.adapter, "CRM", "s@u.test",
                            {"anmelde_adresse": f"{portal.adresse}/login", "adresse": f"{portal.adresse}/start", "zustand": zustand})
    text = await asyncio.to_thread(gespraech.als_text, chef)
    assert "Verbunden sind CRM" in text and "Schaue ich im CRM nach." in text and "Unterseite" in text and "ohne die Chrome-Erweiterung" in text
    gesagt = []
    assert not gespraech.aus_gespraech(chef, "Wie geht's?", "Gut. Und dir?", [], gesagt.append)
    assert not gespraech.aus_gespraech(chef, "", "Schaue ich im CRM nach.", [], gesagt.append)
    assert gespraech.aus_gespraech(chef, "Und gestern?", "Schaue ich im CRM nach. Einen Moment.", ["Wie viele Verträge heute?"], gesagt.append)
    gesprochen = []                                                                         # der gründliche Kopf kündigt es an: gesprochen und gestartet
    gespraech.nach_dem_nachsehen(chef, "Und vorgestern?", [], gesprochen.append, gesagt.append)("Schaue ich im CRM nach. Das dauert einen Moment.")
    gespraech.nach_dem_nachsehen(chef, "Egal", [], gesprochen.append, gesagt.append)("In den Mails finde ich nichts.")
    assert gesprochen == ["Schaue ich im CRM nach. Das dauert einen Moment.", "In den Mails finde ich nichts."]
    for _ in range(200):
        if len(gesagt) >= 2:
            break
        await asyncio.sleep(0.1)
    assert len(await asyncio.to_thread(ablage.anfragen, chef)) == 2
    gesagt.sort(key=lambda text: "Und gestern?" not in text)
    assert "Gestern wurden 12 Verträge gemacht." in gesagt[0] and "„Und gestern?“" in gesagt[0]
    assert "Und gestern? (Davor im Gespräch: Wie viele Verträge heute?)" in [a["frage"] for a in await asyncio.to_thread(ablage.anfragen, chef)]


async def test_fehler_wird_auch_gesagt(verbunden, portal):
    chef = verbunden
    await asyncio.to_thread(verbindung.speichere, chef, CRM.adapter, "CRM", "s@u.test",
                            {"anmelde_adresse": f"{portal.adresse}/login", "adresse": f"{portal.adresse}/start", "zustand": None})
    gesagt = []
    gespraech.aus_gespraech(chef, "Verträge gestern?", "Schaue ich im CRM nach.", [], gesagt.append)
    for _ in range(200):
        if gesagt:
            break
        await asyncio.sleep(0.1)
    assert "nicht geklappt" in gesagt[0] and "neu sehen" in gesagt[0]
