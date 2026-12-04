from server.werkzeuge import tuer


def test_tuer_stellt_das_noetige_bereit():
    assert all(hasattr(tuer, name) for name in tuer.__all__)
    assert {"Werkzeug", "Kontext", "rufe_auf"} <= set(tuer.__all__)
