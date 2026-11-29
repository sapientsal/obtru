from server.mitteilungen import tuer


def test_tuer_stellt_das_noetige_bereit():
    assert all(hasattr(tuer, name) for name in tuer.__all__)
