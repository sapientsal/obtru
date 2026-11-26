from server.werkzeuge._vorlage import tuer


def test_tuer_stellt_das_werkzeug_bereit():
    assert tuer.WERKZEUG.name == "vorlage"
