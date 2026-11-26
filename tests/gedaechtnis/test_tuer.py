from server.gedaechtnis import ablage, tuer


def test_tuer_stellt_das_noetige_bereit():
    assert all(hasattr(tuer, name) for name in tuer.__all__)


def test_kennenlern_auftrag_kennt_den_stand(personen):
    wer = personen["nord_inhaber"]
    assert "- Wer du bist" in tuer.kennenlern_auftrag(wer)
    ablage.lege_an(wer, "ich", "person", "Du führst eine Vertriebsagentur.", "kennenlernen")
    assert "- Wer du bist" not in tuer.kennenlern_auftrag(wer)
