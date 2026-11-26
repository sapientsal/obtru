import pytest
from fastapi import HTTPException

from server.kern import firmen, konten, sitzungen, zugang


def test_ohne_schluessel_kein_zugang():
    for kopf in (None, "", "Basic abc"):
        with pytest.raises(HTTPException) as fehler:
            zugang.schluessel_aus_kopf(kopf)
        assert fehler.value.status_code == 401
    assert zugang.schluessel_aus_kopf("Bearer abc") == "abc"


def test_gesperrte_firma_wird_bei_jeder_anfrage_abgewiesen(db):
    firma = firmen.lege_firma_an("Beispiel GmbH")
    konten.lege_konto_an(firma, "a@beispiel.test", "A", "mitarbeiter", "ein-langes-passwort")
    schluessel = sitzungen.eroeffne(konten.finde_fuer_anmeldung("a@beispiel.test"))
    assert zugang.aktuelles_konto(schluessel)["email"] == "a@beispiel.test"
    assert zugang.konto_aus_schluessel(schluessel)["email"] == "a@beispiel.test"
    assert zugang.konto_aus_schluessel("erfunden") is None
    firmen.setze_status(firma, "gesperrt")
    with pytest.raises(HTTPException) as fehler:
        zugang.aktuelles_konto(schluessel)
    assert fehler.value.status_code == 403
    assert zugang.konto_aus_schluessel(schluessel) is None


def test_rolle_wird_geprueft():
    pruefe = zugang.braucht_rolle("inhaber")
    assert pruefe({"rolle": "inhaber"})["rolle"] == "inhaber"
    with pytest.raises(HTTPException) as fehler:
        pruefe({"rolle": "mitarbeiter"})
    assert fehler.value.status_code == 403
