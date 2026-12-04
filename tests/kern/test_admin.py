from datetime import date

import psycopg
import pytest

from server.kern import admin, firmen, konten, protokoll, verbrauch
from server.kern.datenbank import firmen_verbindung, system_verbindung


def test_admin_sitzung_gilt_und_endet(db):
    schluessel = admin.eroeffne_sitzung()
    assert admin.ist_admin(schluessel)
    assert not admin.ist_admin("erfunden")
    admin.beende_sitzung(schluessel)
    assert not admin.ist_admin(schluessel)


def test_abgelaufene_admin_sitzung_gilt_nicht(db):
    schluessel = admin.eroeffne_sitzung()
    with system_verbindung() as verbindung:
        verbindung.execute("UPDATE admin_sitzungen SET laeuft_ab_am = now() - interval '1 minute'")
    assert not admin.ist_admin(schluessel)


def test_firmen_kommen_nicht_an_admin_sitzungen(db):
    firma = firmen.lege_firma_an("Beispiel GmbH")
    admin.eroeffne_sitzung()
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        with firmen_verbindung(firma) as verbindung:
            verbindung.execute("SELECT * FROM admin_sitzungen")


def test_uebersicht_zeigt_alle_firmen_mit_verbrauch(db):
    tag = date(2026, 11, 26)
    a = firmen.lege_firma_an("Alpha", "aktiv", grenze_ki_aufrufe=10)
    firmen.lege_firma_an("Beta", "test", date(2026, 11, 1))
    konten.lege_konto_an(a, "a@alpha.test", "A", "inhaber", "ein-langes-passwort")
    verbrauch.buche(a, sprachminuten=2.5, ki_aufrufe=9, kosten_mikro=1200000, heute=tag)
    alpha, beta = admin.firmen_uebersicht(tag)
    assert (alpha["name"], alpha["konten"], alpha["module"], alpha["zugang_erlaubt"]) == ("Alpha", 1, [], True)
    assert alpha["verbrauch"]["ki_aufrufe"] == {"wert": 9.0, "grenze": 10, "bewertung": "warnung"}
    assert alpha["verbrauch"]["kosten_cent"]["wert"] == 120
    assert beta["zugang_erlaubt"] is False and "abgelaufen" in beta["zugang_grund"]
    assert beta["verbrauch"]["sprachminuten"]["wert"] == 0


def test_sperren_behaelt_das_ablaufdatum_und_steht_im_protokoll(db):
    firma = firmen.lege_firma_an("Alpha", "test", date(2027, 1, 1))
    konten.lege_konto_an(firma, "a@alpha.test", "A", "inhaber", "ein-langes-passwort")
    assert admin.setze_status(firma, "gesperrt") is True
    gelesen = firmen.lies_firma(firma)
    assert gelesen["status"] == "gesperrt" and gelesen["laeuft_ab_am"] == date(2027, 1, 1)
    eintrag = protokoll.lies(konten.finde_fuer_anmeldung("a@alpha.test"))[0]
    assert eintrag["aktion"] == "status_gesetzt"
    assert eintrag["einzelheiten"] == {"von": "test", "auf": "gesperrt"}


def test_unbekannte_firma_und_unbekannter_status(db):
    import uuid

    assert admin.setze_status(uuid.uuid4(), "gesperrt") is False
    with pytest.raises(ValueError):
        admin.setze_status(uuid.uuid4(), "kaputt")


def test_admin_passwort_aus_der_umgebung(monkeypatch):
    monkeypatch.delenv("OBTRU_ADMIN_PASSWORT", raising=False)
    assert not admin.passwort_verlangt() and not admin.passwort_tauglich() and not admin.pruefe_admin_passwort("")
    monkeypatch.setenv("OBTRU_ADMIN_PASSWORT", "  ein-sehr-langes-passwort \n")
    assert admin.passwort_verlangt() and admin.passwort_tauglich()
    assert admin.pruefe_admin_passwort("ein-sehr-langes-passwort") and admin.pruefe_admin_passwort(" ein-sehr-langes-passwort ")
    assert not admin.pruefe_admin_passwort("ein-sehr-langes-passwor") and not admin.pruefe_admin_passwort("")
    monkeypatch.setenv("OBTRU_ADMIN_PASSWORT", "zu-kurz")
    assert admin.passwort_verlangt() and not admin.passwort_tauglich() and not admin.pruefe_admin_passwort("zu-kurz")

