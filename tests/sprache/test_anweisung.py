from server.sprache.anweisung import baue


def test_anweisung_enthaelt_name_lage_und_regeln():
    text = baue("Salem", "Wartet auf den Vertrag.")
    assert "Assistent von Salem" in text
    assert text.endswith("Gedächtnis:\nWartet auf den Vertrag.")
    assert "rate nie" in text and "Freigabe" in text
    assert "Sprich Salem nicht ständig mit Namen an" in text
    assert "zwei bis fünf Wörtern" in text
    assert "Versprich nichts" in text and "Sag dann nie das Gedächtnis auf" in text


def test_ohne_lage():
    assert baue("Salem", "  ").endswith("Du kennst die Person noch nicht.")


def test_zusatz_steht_zwischen_regeln_und_gedaechtnis():
    text = baue("Salem", "Eintrag", "Du führst ein Kennenlernen.")
    assert text.index("Versprich nichts") < text.index("Du führst ein Kennenlernen.") < text.index("Gedächtnis:")
