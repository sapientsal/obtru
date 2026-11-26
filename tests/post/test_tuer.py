from server.post import ablage, tuer
from tests.post.hilfe import mail


def test_tuer_stellt_das_noetige_bereit():
    assert all(hasattr(tuer, name) for name in tuer.__all__)


def test_beim_trennen_verschwindet_das_gelesene(personen):
    chef = personen["nord_inhaber"]
    ablage.speichere_mails(chef, [mail("m1")])
    tuer.bei_trennen(chef, "anderer_adapter")
    assert ablage.bekannte(chef, ["m1"]) == {"m1"}
    tuer.bei_trennen(chef, "outlook")
    assert ablage.bekannte(chef, ["m1"]) == set()
