from server.werkzeuge.kalender import tuer


def test_tuer_stellt_das_werkzeug_bereit():
    assert tuer.WERKZEUG.name == "termin_eintragen"
