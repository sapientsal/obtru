from server.sprache import wahl


def test_nur_bekannte_felder_mit_passender_art_bleiben():
    roh = {"kopf": "claude", "stimme": "s1", "voreilig": False, "schwelleEnde": 0.6, "schwelleFrueh": True,
           "boese": "<script>", "modell": "x" * 500, "laufend": "ja"}
    assert wahl.saeubere(roh) == {"kopf": "claude", "stimme": "s1", "voreilig": False, "schwelleEnde": 0.6}


def test_wahl_wird_je_konto_gemerkt(personen):
    wer = personen["nord_inhaber"]
    assert wahl.lies(wer) == {}
    wahl.speichere(wer, {"stimme": "s1", "schwelleEnde": 0.6})
    wahl.speichere(wer, {"stimme": "s2", "unbekannt": 1})
    assert wahl.lies(wer) == {"stimme": "s2"}
    assert wahl.lies(personen["nord_mitarbeiter"]) == {}
    assert wahl.lies(personen["sued_inhaber"]) == {}
