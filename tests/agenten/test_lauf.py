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
