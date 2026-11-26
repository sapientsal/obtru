from server.sprache import tuer


def test_tuer_stellt_die_adressen_bereit():
    assert tuer.router.prefix == "/sprache"
