from server.meetings import nacherzaehlen


def test_auftrag_nennt_die_person_und_haelt_obtru_zurueck():
    text = nacherzaehlen.auftrag("Salem")
    assert "von Salem ein Meeting nacherzählen" in text and "Halte dich zurück" in text
    assert nacherzaehlen.EROEFFNUNG.startswith("(")
