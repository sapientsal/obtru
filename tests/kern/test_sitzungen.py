from server.kern import firmen, konten, sitzungen
from server.kern.datenbank import system_verbindung


def konto(db_name="a@beispiel.test"):
    firma = firmen.lege_firma_an("Beispiel GmbH")
    konten.lege_konto_an(firma, db_name, "A", "inhaber", "ein-langes-passwort")
    return konten.finde_fuer_anmeldung(db_name)


def test_schluessel_fuehrt_zum_konto_und_endet_beim_abmelden(db):
    wer = konto()
    schluessel = sitzungen.eroeffne(wer)
    gefunden = sitzungen.finde_konto(schluessel)
    assert gefunden["id"] == wer["id"]
    assert "passwort_hash" not in gefunden
    sitzungen.beende(wer, schluessel)
    assert sitzungen.finde_konto(schluessel) is None


def test_schluessel_steht_nicht_im_klartext_in_der_datenbank(db):
    schluessel = sitzungen.eroeffne(konto())
    with system_verbindung() as verbindung:
        gespeichert = verbindung.execute("SELECT schluessel_hash FROM sitzungen").fetchone()
    assert gespeichert["schluessel_hash"] != schluessel


def test_falscher_und_abgelaufener_schluessel_gelten_nicht(db):
    schluessel = sitzungen.eroeffne(konto())
    assert sitzungen.finde_konto("erfunden") is None
    with system_verbindung() as verbindung:
        verbindung.execute("UPDATE sitzungen SET laeuft_ab_am = now() - interval '1 minute'")
    assert sitzungen.finde_konto(schluessel) is None
