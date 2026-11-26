from server.sprache.anweisung import baue


def test_anweisung_enthaelt_name_lage_und_regeln():
    text = baue("Salem", "Wartet auf den Vertrag.")
    assert "Assistent von Salem" in text
    assert text.endswith("Lage:\nWartet auf den Vertrag.")
    assert "rate nie" in text and "Freigabe" in text
    assert "Sprich Salem nicht ständig mit Namen an" in text
    assert "zwei bis fünf Wörtern" in text
    assert "Versprich nichts" in text and "Sag dann nie die Lage auf" in text


def test_ohne_lage():
    assert baue("Salem", "  ").endswith("Noch nichts hinterlegt.")
