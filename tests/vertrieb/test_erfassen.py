import asyncio
from datetime import date

import pytest

from server.anbieter import tuer as anbieter
from server.anbindungen import verbindung
from server.kern import protokoll, tresor
from server.portale import ablage as portal_ablage
from server.vertrieb import ablage, erfassen
from server.vertrieb.erfassen import Gefunden, Kennzahl

UMSATZ_GESTERN = """Umsatz
Heute Gestern Woche Monat
Gestern, 26. November
Verträge 15 -2  Umsatz Firma 2.776 € -244 €  Provision Vertrieb 1.669 €  Marge 1.107 € 40 % vom Umsatz
Vergleich mit letztem Donnerstag: 17 Verträge · 3.020 € Umsatz
3 Verträge DG: Provision wird noch ermittelt
Nach Team: Team Daran Yildiz 4 Verträge 800 €"""


def test_zeitraum_einordnen():
    heute = date(2026, 11, 27)
    ordne = lambda s, z: erfassen.ordne(Kennzahl(schluessel=s, zeitraum=z, wert=1), heute)  # noqa: E731
    assert ordne("vertraege_tag", "2026-11-26")["tag"] == date(2026, 11, 26)
    assert ordne("vertraege_woche", "2026-11-26")["tag"] == date(2026, 11, 23)                # Montag
    assert ordne("umsatz_monat", "2026-11-26")["tag"] == date(2026, 11, 1)
    assert ordne("freie_gebiete", "2025-01-01")["tag"] == heute                                 # Bestand gilt heute
    assert ordne("vertraege_tag", "2026-11-28") is None and ordne("vertraege_tag", "gestern") is None
    assert ordne("vertraege_tag", "2024-01-01") is None


@pytest.fixture
def mit_crm(personen, monkeypatch):
    monkeypatch.setenv("OBTRU_TRESOR_SCHLUESSEL", tresor.neuer_schluessel())
    chef = personen["nord_inhaber"]
    verbindung.speichere(chef, "portal_crm", "CRM", "Salem", {"adresse": "https://crm/start", "zustand": None})
    monkeypatch.setattr(erfassen, "heute", lambda: date(2026, 11, 27))
    return chef


async def test_zieht_kennzahlen_heraus_nur_wenn_noetig(mit_crm, monkeypatch):
    chef, gesehen = mit_crm, []
    assert await erfassen.erfasse(chef) == {"status": "kein_stand"}
    await asyncio.to_thread(portal_ablage.speichere_stand, chef, "crm", "https://crm/umsatz#obtru:Gestern", "Umsatz › Gestern", UMSATZ_GESTERN)

    async def arbeite(auftrag, daten, form, beilagen=None):
        gesehen.append(daten)
        return Gefunden(kennzahlen=[Kennzahl(schluessel="vertraege_tag", zeitraum="2026-11-26", wert=15, quelle="https://crm/umsatz#obtru:Gestern"),
                                    Kennzahl(schluessel="umsatz_tag", zeitraum="2026-11-26", wert=2776),
                                    Kennzahl(schluessel="vertraege_tag", zeitraum="2026-12-24", wert=99)]), {
            "modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 3000, "ausgabe": 100, "cache_gelesen": 0}

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    assert await erfassen.erfasse(chef) == {"status": "erfasst", "anzahl": 2}
    daten = gesehen[0]
    assert daten["heute"] == "2026-11-27" and daten["wochentag"] == "Freitag" and "Verträge 15" in daten["seiten"][0]["text"]
    assert set(daten["gesucht"]) == set(erfassen.KENNZAHLEN)
    aktuell = await asyncio.to_thread(ablage.aktuell, chef)
    assert aktuell["vertraege_tag"]["wert"] == 15 and aktuell["vertraege_tag"]["tag"] == date(2026, 11, 26) and aktuell["umsatz_tag"]["wert"] == 2776
    assert await erfassen.erfasse(chef) == {"status": "zu_frueh"} and len(gesehen) == 1          # höchstens alle drei Stunden
    assert (await erfassen.erfasse(chef, erzwingen=True))["status"] == "erfasst" and len(gesehen) == 2
    assert any(e["aktion"] == "kennzahlen_erfasst" for e in await asyncio.to_thread(protokoll.lies, chef))


async def test_ohne_crm_passiert_nichts(personen):
    assert await erfassen.erfasse(personen["nord_inhaber"]) == {"status": "kein_crm"}
