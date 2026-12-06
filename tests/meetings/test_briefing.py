from server.meetings import ablage, briefing


def test_wartende_ergebnisse(personen):
    chef = personen["nord_inhaber"]
    assert briefing.briefing(chef) is None
    nummer = ablage.lege_an(chef, "nacherzaehlt", [{"wer": "x", "text": "y"}])
    ablage.setze_ergebnis(chef, nummer, "Jour fixe", [])
    ablage.setze_status(chef, nummer, "bereit")
    assert briefing.briefing(chef).zeilen == ["Das Ergebnis des Meetings „Jour fixe“ wartet auf deine Freigabe."]
    zweites = ablage.lege_an(chef, "nacherzaehlt", [{"wer": "x", "text": "y"}])
    ablage.setze_status(chef, zweites, "bereit")
    assert briefing.briefing(chef).zeilen == ["2 Meeting-Ergebnisse warten auf deine Freigabe."]
