import psycopg
import pytest

from server.kern import firmen, konten


@pytest.fixture
def team(db):
    firma = firmen.lege_firma_an("Beispiel GmbH")
    anlegen = lambda email, rolle, chef=None: konten.lege_konto_an(  # noqa: E731
        firma, email, email.split("@")[0], rolle, "ein-langes-passwort", vorgesetzter_id=chef)
    inhaber = anlegen("Chefin@beispiel.test", "inhaber")
    leitung = anlegen("leitung@beispiel.test", "fuehrungskraft")
    anlegen("mit1@beispiel.test", "mitarbeiter", leitung)
    anlegen("mit2@beispiel.test", "mitarbeiter")
    return {"firma": firma, "inhaber": inhaber, "leitung": leitung}


def emails(konto):
    return sorted(zeile["email"] for zeile in konten.sichtbare_konten(konto))


def test_anmeldung_findet_konto_unabhaengig_von_schreibweise(team):
    konto = konten.finde_fuer_anmeldung("  CHEFIN@beispiel.test ")
    assert konto["id"] == team["inhaber"]
    assert konto["passwort_hash"].startswith("$argon2")


def test_inhaber_sieht_alle(team):
    assert len(emails(konten.finde_fuer_anmeldung("chefin@beispiel.test"))) == 4


def test_fuehrungskraft_sieht_sich_und_ihr_team(team):
    assert emails(konten.finde_fuer_anmeldung("leitung@beispiel.test")) == [
        "leitung@beispiel.test", "mit1@beispiel.test"]


def test_mitarbeiter_sieht_nur_sich(team):
    assert emails(konten.finde_fuer_anmeldung("mit1@beispiel.test")) == ["mit1@beispiel.test"]


def test_unbekannte_rolle_und_doppelte_email_werden_abgelehnt(team):
    with pytest.raises(ValueError):
        konten.lege_konto_an(team["firma"], "x@beispiel.test", "X", "admin", "ein-langes-passwort")
    with pytest.raises(psycopg.errors.UniqueViolation):
        konten.lege_konto_an(team["firma"], "mit1@beispiel.test", "X", "mitarbeiter", "ein-langes-passwort")


def test_kuerzlich_aktive_nur_mit_eigener_benutzung_und_zugang(personen):
    from server.kern import datenbank, protokoll

    chef, mitarbeiter, sued = personen["nord_inhaber"], personen["nord_mitarbeiter"], personen["sued_inhaber"]
    assert konten.kuerzlich_aktive() == []
    protokoll.protokolliere(chef["firma_id"], "sprache", "gespraech", chef["id"])
    protokoll.protokolliere(mitarbeiter["firma_id"], "hinweise", "erkannt", mitarbeiter["id"])       # Hintergrundlauf zählt nicht
    protokoll.protokolliere(sued["firma_id"], "aufgaben", "angelegt", sued["id"])
    assert sorted(k["email"] for k in konten.kuerzlich_aktive()) == ["inhaber@nord.test", "inhaber@sued.test"]
    with datenbank.system_verbindung() as verbindung:
        verbindung.execute("UPDATE firmen SET status = 'gesperrt' WHERE id = %s", (sued["firma_id"],))
        verbindung.execute("UPDATE protokoll SET zeit = now() - interval '10 days' WHERE konto_id = %s", (chef["id"],))
    assert konten.kuerzlich_aktive() == []
