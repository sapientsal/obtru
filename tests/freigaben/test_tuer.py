from server.freigaben import tuer


def test_tuer_stellt_das_noetige_bereit():
    assert set(tuer.__all__) == {"beantrage", "entscheide", "router", "setze_ausfuehrer"}
    assert all(hasattr(tuer, name) for name in tuer.__all__)
