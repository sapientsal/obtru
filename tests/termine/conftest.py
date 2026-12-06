from datetime import datetime

import pytest

from server.anbieter import tuer as anbieter
from server.anbindungen import tuer as anbindungen

FREITAG = datetime(2026, 12, 4, 10, 0)


def wunsch(**mehr) -> dict:
    return {"aktion": "anlegen", "titel": "Preisliste mit Tim", "beginn": FREITAG, "ende": datetime(2026, 12, 4, 11, 0), "ganztag": False,
            "ort": "Büro", "teilnehmer": ["tim@unfold.test"], "teilnehmer_namen": [], "notiz": "", "bezug_fremd_id": "", "bezug_titel": "", **mehr}


@pytest.fixture
def outlook(mit_vorlage, monkeypatch):
    """Ein verbundener Outlook-Kalender, der nur festhält, was eingetragen würde."""
    teile = {"gerufen": [], "kaputt": False}

    async def zugang(konto, fach=""):
        return "zu"

    async def lege_an(z, termin):
        if teile["kaputt"]:
            raise anbieter.AnbieterFehler("Microsoft 503")
        teile["gerufen"].append(("anlegen", termin))
        return "ev1"

    async def aendere(z, fremd_id, termin):
        teile["gerufen"].append(("aendern", fremd_id, termin))

    async def sage_ab(z, fremd_id):
        teile["gerufen"].append(("absagen", fremd_id))

    monkeypatch.setattr(anbindungen, "verbindungen", lambda konto: {"outlook": {"status": "verbunden"}})
    monkeypatch.setattr(anbindungen, "outlook_zugang", zugang)
    monkeypatch.setattr(anbieter.microsoft_kalender, "lege_an", lege_an)
    monkeypatch.setattr(anbieter.microsoft_kalender, "aendere", aendere)
    monkeypatch.setattr(anbieter.microsoft_kalender, "sage_ab", sage_ab)
    return teile
