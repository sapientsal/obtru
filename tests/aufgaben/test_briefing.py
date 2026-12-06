from datetime import timedelta

from server.aufgaben import ablage, briefing


def test_ueberfaellig_heute_und_vorschlaege(personen):
    chef, kollege = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    assert briefing.briefing(chef) is None
    tag = ablage.heute()
    ablage.lege_an(chef, "Rückruf Mössbauer", faellig_am=tag - timedelta(days=1))
    ablage.lege_an(chef, "König nachfassen", faellig_am=tag)
    ablage.lege_an(chef, "Später", faellig_am=tag + timedelta(days=3))
    ablage.lege_an(chef, "Für Tim", fuer=kollege["id"], faellig_am=tag)
    teil = briefing.briefing(chef)
    assert teil.zeilen == ["Überfällig ist: Rückruf Mössbauer.", "Heute fällig: König nachfassen."]
    assert teil.daten["heute_faellig"] == [{"titel": "König nachfassen", "art": "aufgabe"}]


def test_viele_werden_gekuerzt():
    assert briefing._namen(["a", "b", "c", "d", "e"]) == "a, b, c und 2 weitere"
