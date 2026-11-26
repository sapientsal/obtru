from server.gedaechtnis import kennenlernen


def test_am_anfang_ist_alles_offen():
    stand = kennenlernen.stand([])
    assert (stand["erledigt"], stand["anzahl"]) == (0, 6)
    assert stand["naechstes"] == "Wer du bist und was deine Firma macht"


def test_themen_mit_eintrag_gelten_als_erledigt():
    stand = kennenlernen.stand([{"art": "person"}, {"art": "stil"}, {"art": "sonstiges"}])
    assert stand["erledigt"] == 2 and stand["naechstes"] == "Wie du arbeitest"
    alle = kennenlernen.stand([{"art": art} for art in ("person", "stil", "arbeitsweise", "entscheiden", "ziele", "vorhaben")])
    assert alle["erledigt"] == 6 and alle["naechstes"] is None


def test_auftrag_nennt_nur_offene_themen():
    text = kennenlernen.auftrag("Salem", [{"art": "person"}])
    assert "Salem" in text and "- Wie du schreibst und sprichst" in text
    assert "- Wer du bist" not in text and "nur eine Frage" in text
    assert "was sich geändert hat" in kennenlernen.auftrag("Salem", [{"art": art} for art, _ in kennenlernen.THEMEN])
