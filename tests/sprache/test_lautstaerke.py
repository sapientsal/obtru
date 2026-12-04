from array import array

from server.sprache.lautstaerke import Sprechuhr, pegel


def ton(staerke: int, laenge: int = 320) -> bytes:
    return array("h", [staerke, -staerke] * (laenge // 2)).tobytes()


def test_pegel():
    assert pegel(ton(0)) == 0
    assert pegel(ton(1000)) == 1000
    assert pegel(b"") == 0
    assert pegel(b"\x01") == 0


def test_uhr_merkt_sich_das_letzte_laute_stueck():
    uhr = Sprechuhr()
    assert uhr.hoere(ton(50), 1.0) is False
    assert uhr.zuletzt_gesprochen is None
    assert uhr.hoere(ton(4000), 2.0) is True
    assert uhr.hoere(ton(4000), 2.5) is True
    assert uhr.hoere(ton(50), 3.0) is False
    assert uhr.zuletzt_gesprochen == 2.5


def test_lautes_grundrauschen_gilt_nicht_als_sprechen():
    uhr = Sprechuhr()
    for schritt in range(200):
        uhr.hoere(ton(300), schritt * 0.02)
    assert uhr.hoere(ton(600), 5.0) is False
    assert uhr.hoere(ton(3000), 5.1) is True
