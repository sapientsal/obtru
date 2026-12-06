import asyncio

import pytest

from server.agenten import ablage, lauf as lauf_modul
from server.agenten.lauf import lauf


def test_ein_lauf_mit_schritten_und_ergebnis(personen, monkeypatch):
    chef = personen["nord_inhaber"]
    monkeypatch.setattr(lauf_modul, "TAKT_SEKUNDEN", 0)

    async def arbeit():
        async with lauf(chef, "browser", "Händler lesen") as jetzt:
            jetzt.schritt("Öffne Zeile 25 von 101 …")
            stand = ablage.laeufe(chef)[0]
            assert (stand["status"], stand["fortschritt"], stand["gesamt"]) == ("laeuft", 25, 101)     # der Balken aus dem Text
            jetzt.ergebnis = "101 Händler gelesen"

    asyncio.run(arbeit())
    assert ablage.laeufe(chef)[0]["ergebnis"] == "101 Händler gelesen"


def test_fehler_im_lauf_und_selbst_gemeldete_fehler(personen):
    chef = personen["nord_inhaber"]

    async def kaputt():
        async with lauf(chef, "post", "Mails senden"):
            raise RuntimeError("Gmail weg")

    with pytest.raises(RuntimeError):
        asyncio.run(kaputt())
    assert (ablage.laeufe(chef)[0]["status"], ablage.laeufe(chef)[0]["fehler"]) == ("fehler", "Gmail weg")

    async def gefangen():
        async with lauf(chef, "schreib", "Mails schreiben") as jetzt:
            jetzt.fehler = "KI nicht erreichbar"

    asyncio.run(gefangen())
    assert ablage.laeufe(chef)[0]["fehler"] == "KI nicht erreichbar"
    with pytest.raises(ValueError):
        asyncio.run(_unbekannt(chef))


async def _unbekannt(konto):
    async with lauf(konto, "kaffee", "Kaffee kochen"):
        pass


def test_festhalten_darf_die_arbeit_nie_stoeren(personen, monkeypatch):
    def kaputt(*args, **kwargs):
        raise OSError("Datenbank weg")

    monkeypatch.setattr(ablage, "beginne", kaputt)
    erledigt = []

    async def arbeit():
        async with lauf(personen["nord_inhaber"], "post", "Listen holen") as jetzt:
            jetzt.schritt("geht trotzdem")
            erledigt.append(True)

    asyncio.run(arbeit())
    assert erledigt == [True]


async def test_gescheiterter_lauf_meldet_sich(personen, monkeypatch):
    from server.agenten import lauf as modul

    chef = personen["nord_inhaber"]
    gemeldet = []
    monkeypatch.setattr(modul.mitteilungen, "melde", lambda *a: gemeldet.append(a))
    async with modul.lauf(chef, "post", "Mails senden") as jetzt:
        jetzt.fehler = "Postausgang nicht erreichbar"
    with pytest.raises(RuntimeError):
        async with modul.lauf(chef, "browser", "HubSpot lesen"):
            raise RuntimeError("Seite weg")
    async with modul.lauf(chef, "post", "Listen holen") as jetzt:
        jetzt.ergebnis = "2 Listen"
    assert [(a[1], a[2], a[3], a[4]) for a in gemeldet] == [
        ("fehler", "Post-Agent: Mails senden", "Hat nicht geklappt: Postausgang nicht erreichbar", "agenten"),
        ("fehler", "Browser-Agent: HubSpot lesen", "Hat nicht geklappt: Seite weg", "agenten")]
