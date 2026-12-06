from datetime import timedelta

import pytest

from server.anbieter import tuer as anbieter
from server.anbindungen import tuer as anbindungen
from uuid import uuid4

from server.post import ablage, google_termine, tuer, ueberblick

MORGEN = (ueberblick.heute() + timedelta(days=1)).isoformat()          # ein festes Datum läge irgendwann in der Vergangenheit
TERMIN = {"fremd_id": "g1", "titel": "Jour fixe", "beginn": f"{MORGEN}T09:00:00", "ende": f"{MORGEN}T10:00:00", "ganztag": False,
          "ort": "", "online": False, "teilnehmer": [], "abgesagt": False}


@pytest.fixture
def google(monkeypatch):
    teile = {"verbunden": {"google_kalender": {"status": "verbunden"}}, "gemeldet": [], "kaputt": False}

    async def zugang(konto, fach=""):
        return "zu"

    async def termine(z, von, bis):
        if teile["kaputt"]:
            raise anbieter.AnbieterFehler("Google 500")
        teile["zeitraum"] = (von, bis)
        return [TERMIN]

    monkeypatch.setattr(anbindungen, "verbindungen", lambda konto: teile["verbunden"])
    monkeypatch.setattr(anbindungen, "google_kalender_zugang", zugang)
    monkeypatch.setattr(anbindungen, "melde_verbindung", lambda konto, adapter, fehler="", abgerufen=False: teile["gemeldet"].append((fehler, abgerufen)))
    monkeypatch.setattr(anbieter.google_kalender, "termine", termine)
    return teile


async def test_termine_landen_bei_den_anderen(personen, google):
    chef = personen["nord_inhaber"]
    assert await google_termine.gleiche_ab(chef) == {"termine": 1}
    von, bis = google["zeitraum"]
    assert (bis - von).days == 15 and google["gemeldet"] == [("", True)]
    gespeichert = ablage.termine(chef, von.date(), 16)
    assert [t["titel"] for t in gespeichert] == ["Jour fixe"]
    tuer.bei_trennen(chef, "google_kalender", uuid4())
    assert ablage.termine(chef, von.date(), 16) == []


async def test_outlook_hat_vorrang_und_fehler_steht_an_der_verbindung(personen, google):
    chef = personen["nord_inhaber"]
    google["verbunden"] = {"outlook": {}, "google_kalender": {}}
    assert await google_termine.gleiche_ab(chef) is None
    google["verbunden"] = {}
    assert await google_termine.gleiche_ab(chef) is None
    google["verbunden"] = {"google_kalender": {}}
    google["kaputt"] = True
    with pytest.raises(anbieter.AnbieterFehler):
        await google_termine.gleiche_ab(chef)
    assert google["gemeldet"] == [("Google 500", False)]
    assert ueberblick.heute()
