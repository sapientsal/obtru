import asyncio
from datetime import UTC, datetime

from server.archiv import ablage, nachschlagen

JETZT = datetime(2026, 11, 24, 9, 0, tzinfo=UTC)
GESPRAECH = [{"wer": "Du", "text": "Guten Morgen."}, {"wer": "Obtru", "text": "Morgen!"},
             {"wer": "Du", "text": "Tim bekommt die Preisliste für die Corsa bis Freitag."},
             {"wer": "Obtru", "text": "Ich lege eine Aufgabe an."}, {"wer": "Du", "text": "Danke."}, {"wer": "Du", "text": "Tschüss."}]


def test_stellen_mit_nachbarn():
    text = nachschlagen.stellen({"eintraege": GESPRAECH}, ["Preisliste"])
    assert text == "Obtru: Morgen! … Du: Tim bekommt die Preisliste für die Corsa bis Freitag. … Obtru: Ich lege eine Aufgabe an."


def test_fundstellen_mit_datum_und_ehrlich_ohne_treffer(personen):
    chef = personen["nord_inhaber"]
    assert nachschlagen.als_text(chef) == ""
    nummer = ablage.speichere(chef, "gespraech", GESPRAECH, JETZT)
    ablage.setze_zusammenfassung(chef, nummer, "Preisliste für Tim", "")
    gefunden = nachschlagen.fundstellen(chef, "Was hab ich letzte Woche zu Tim gesagt?")
    assert gefunden.startswith("- Gespräch vom 24.11.2026 („Preisliste für Tim“): ") and "bis Freitag" in gefunden
    assert nachschlagen.fundstellen(chef, "Was ist mit dem Stromtarif?") == ""
    assert "Rate nicht" in nachschlagen.antwort_anweisung("Stromtarif?", "")
    assert "nenn das Datum" in nachschlagen.antwort_anweisung("Tim?", gefunden)
    assert "Ich schaue in unseren früheren Gesprächen nach." in nachschlagen.als_text(chef)


async def test_fester_satz_loest_aus(personen):
    chef = personen["nord_inhaber"]
    ablage.speichere(chef, "gespraech", GESPRAECH, JETZT)
    gesagt = []
    assert not nachschlagen.aus_gespraech(chef, "Gern.", "Tim?", gesagt.append)
    assert nachschlagen.aus_gespraech(chef, "Ich schaue in unseren früheren Gesprächen nach.", "Was war mit Tim?", gesagt.append)
    for _ in range(50):
        if gesagt:
            break
        await asyncio.sleep(0.02)
    assert "Preisliste" in gesagt[0]
