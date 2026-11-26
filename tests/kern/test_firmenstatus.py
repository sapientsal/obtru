from datetime import date

from server.kern.firmenstatus import pruefe_zugang

HEUTE = date(2026, 11, 26)


def test_aktive_firma_darf_rein():
    assert pruefe_zugang("aktiv", None, HEUTE).erlaubt


def test_gesperrte_firma_darf_nicht_rein():
    zugang = pruefe_zugang("gesperrt", None, HEUTE)
    assert not zugang.erlaubt and "gesperrt" in zugang.grund


def test_testphase_gilt_bis_einschliesslich_ablauftag():
    assert pruefe_zugang("test", HEUTE, HEUTE).erlaubt
    zugang = pruefe_zugang("test", date(2026, 11, 25), HEUTE)
    assert not zugang.erlaubt and "Testphase" in zugang.grund and "25.11.2026" in zugang.grund


def test_abgelaufene_demo_und_abgelaufenes_abo():
    assert "Demo" in pruefe_zugang("demo", date(2026, 1, 1), HEUTE).grund
    assert not pruefe_zugang("aktiv", date(2026, 1, 1), HEUTE).erlaubt


def test_unbekannter_status_darf_nicht_rein():
    assert not pruefe_zugang("irgendwas", None, HEUTE).erlaubt
