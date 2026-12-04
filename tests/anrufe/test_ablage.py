import pytest

from server.anrufe import ablage
from server.meetings import ablage as meetings


def test_auswertung_gehoert_der_person(personen):
    chef, kollege, fremd = personen["nord_inhaber"], personen["nord_mitarbeiter"], personen["sued_inhaber"]
    anruf = meetings.lege_an(chef, "anruf", [{"wer": "Stimme 1", "text": "Guten Tag"}])
    assert ablage.hole(chef, anruf) is None and ablage.kurz(chef) == {}
    ablage.setze(chef, anruf, "laeuft")
    assert ablage.hole(chef, anruf)["status"] == "laeuft" and ablage.kurz(chef)[anruf] == {"stand": "laeuft", "gesamt": None, "kunde": "", "ergebnis": ""}
    ablage.setze(chef, anruf, "fertig", {"gesamt": 7, "kunde": "Herr Brandt", "ergebnis": "termin"}, {"redeanteil": 48})
    stand = ablage.hole(chef, anruf)
    assert stand["status"] == "fertig" and stand["auswertung"]["kunde"] == "Herr Brandt" and stand["kennzahlen"] == {"redeanteil": 48}
    assert ablage.kurz(chef)[anruf] == {"stand": "fertig", "gesamt": 7, "kunde": "Herr Brandt", "ergebnis": "termin"}
    assert ablage.hole(kollege, anruf) is None and ablage.kurz(kollege) == {} and ablage.hole(fremd, anruf) is None      # nur die Person selbst
    ablage.setze(kollege, anruf, "fehler")                                                                               # ein Kollege überschreibt nichts
    assert ablage.hole(chef, anruf)["status"] == "fertig"
    with pytest.raises(ValueError):
        ablage.setze(chef, anruf, "erfunden")
    meetings.loesche(chef, anruf)
    assert ablage.hole(chef, anruf) is None                                                                              # mit dem Anruf verschwindet die Auswertung
