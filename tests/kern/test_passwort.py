import pytest

from server.kern import passwort


def test_passwort_wird_nicht_im_klartext_gespeichert():
    gespeichert = passwort.hash_passwort("ein-langes-passwort")
    assert "ein-langes-passwort" not in gespeichert
    assert passwort.pruefe_passwort(gespeichert, "ein-langes-passwort")
    assert not passwort.pruefe_passwort(gespeichert, "falsches-passwort")


def test_kaputte_pruefsumme_gilt_als_falsch():
    assert not passwort.pruefe_passwort("x", "egal-was-hier-steht")


def test_zu_kurzes_passwort_wird_abgelehnt():
    with pytest.raises(ValueError):
        passwort.hash_passwort("kurz")


def test_schluessel_sind_zufaellig_und_pruefsumme_stabil():
    a, b = passwort.neuer_schluessel(), passwort.neuer_schluessel()
    assert a != b
    assert passwort.schluessel_hash(a) == passwort.schluessel_hash(a) != a
