from server.kern.bremse import Bremse


def test_nach_fuenf_fehlversuchen_ist_pause():
    bremse = Bremse(maximal=5, fenster=900)
    for sekunde in range(4):
        bremse.fehlversuch("a@b.de", jetzt=100 + sekunde)
    assert not bremse.gesperrt("a@b.de", jetzt=110)
    bremse.fehlversuch("a@b.de", jetzt=110)
    assert bremse.gesperrt("a@b.de", jetzt=111)
    assert not bremse.gesperrt("andere@b.de", jetzt=111)


def test_pause_endet_nach_dem_zeitfenster_und_nach_erfolg():
    bremse = Bremse(maximal=2, fenster=60)
    bremse.fehlversuch("a", jetzt=1)
    bremse.fehlversuch("a", jetzt=2)
    assert bremse.gesperrt("a", jetzt=30)
    assert not bremse.gesperrt("a", jetzt=100)
    bremse.fehlversuch("b", jetzt=1)
    bremse.fehlversuch("b", jetzt=2)
    bremse.erfolg("b")
    assert not bremse.gesperrt("b", jetzt=3)
