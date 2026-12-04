import asyncio

import pytest

from server.aufgaben import ablage, planschritte


def test_erinnern_legt_eine_aufgabe_mit_datum_an(personen):
    chef = personen["nord_inhaber"]
    ergebnis = asyncio.run(planschritte.erinnern(chef, {"text": "Händler ohne Antwort nachfassen", "wann": "2026-11-29"}, {}))
    assert ergebnis == "Aufgabe „Händler ohne Antwort nachfassen“ angelegt, fällig am 29.11."
    aufgabe = next(a for a in ablage.ueberblick(chef) if a["titel"] == "Händler ohne Antwort nachfassen")
    assert aufgabe["faellig_am"] == "2026-11-29" and not aufgabe["nur_vorschlag"]
    assert asyncio.run(planschritte.erinnern(chef, {"text": "Ohne Datum", "wann": "morgen"}, {})) == "Aufgabe „Ohne Datum“ angelegt"
    with pytest.raises(ValueError, match="fehlt"):
        asyncio.run(planschritte.erinnern(chef, {"text": " "}, {}))
