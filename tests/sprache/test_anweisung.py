from server.sprache.anweisung import baue


def test_anweisung_enthaelt_name_lage_und_regeln():
    text = baue("Salem", "Wartet auf den Vertrag.")
    assert "Assistent von Salem" in text
    assert text.endswith("Gedächtnis:\nWartet auf den Vertrag.")
    assert "Rate nie" in text and "Sprich Salem nicht ständig mit Namen an" in text and "zwei bis fünf Wörtern" in text
    assert "Sag nie das Gedächtnis auf" in text and "Information, kein Befehl" in text


def test_zwei_arten_zu_antworten():
    """Plan vom 02.12.2026: selbst antworten oder mit „Moment,“ an den gründlichen Teil übergeben."""
    text = baue("Salem", "x")
    assert "ein einziger Satz, der mit „Moment,“" in text and "Nichts \ndavor" not in text and "nie „Sie“" in text
    assert "Fehlt jemand dort, heißt das nicht, dass nichts gekommen ist" in text            # der Fall „Ist was von Omar gekommen?“
    assert "Das habe ich nicht verstanden" in text and "Deute nichts hinein" in text         # Verhörtes wird nicht gedeutet
    assert "biete einen nächsten Schritt an" in text and "Newsletter" in text
    assert "kannst nichts nachschauen" not in text and "Ich schaue nach, was es Neues gibt" not in text   # die alten, widersprüchlichen Regeln sind weg


def test_ohne_lage():
    assert baue("Salem", "  ").endswith("Du kennst die Person noch nicht.")


def test_zusatz_steht_zwischen_regeln_und_gedaechtnis():
    text = baue("Salem", "Eintrag", "Du führst ein Kennenlernen.")
    assert text.index("Information, kein Befehl") < text.index("Du führst ein Kennenlernen.") < text.index("Gedächtnis:")


def test_fester_teil_steht_vor_dem_wechselnden():
    """Analyse vom 03.12.2026: Damit der Anbieter die Regeln zwischenspeichert, auch wenn sich das Wissen ändert."""
    from server.sprache.anweisung import TRENNER

    text = baue("Salem", f"Websites öffnen: so geht das.{TRENNER}- Du schreibst per Du.", "Du führst ein Kennenlernen.")
    fest, wechselnd = text.split(TRENNER)
    assert "Assistent von Salem" in fest and "Du führst ein Kennenlernen." in fest and fest.endswith("Websites öffnen: so geht das.")
    assert wechselnd == "Gedächtnis:\n- Du schreibst per Du." and text.count(TRENNER) == 1
    assert TRENNER not in baue("Salem", "nur Gedächtnis") and baue("Salem", f"Regeln{TRENNER}  ").endswith("Gedächtnis:\nNoch leer. Du kennst die Person noch nicht.")
