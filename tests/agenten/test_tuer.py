from server.agenten import tuer


def test_tuer_stellt_das_noetige_bereit():
    assert all(hasattr(tuer, name) for name in tuer.__all__) and set(tuer.AGENTEN) == {"post", "browser", "schreib", "recherche"}
