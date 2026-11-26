"""Der Nachweis für Etappe 1: Zwei Firmen sehen keine Daten der anderen.

Geprüft wird direkt an der Datenbank, also unabhängig vom Programm darüber.
"""

import uuid

import psycopg
import pytest

from server.kern.datenbank import firmen_verbindung

TABELLEN_MIT_FIRMA = ("konten", "sitzungen", "verbrauch", "protokoll", "freigaben", "sprach_lage", "sprach_wahl", "sprach_aufnahmen", "sprach_testlaeufe", "gedaechtnis")


def test_jede_firma_sieht_nur_eigene_konten(zwei_firmen):
    for kurz, firma in zwei_firmen.items():
        with firmen_verbindung(firma) as verbindung:
            zeilen = verbindung.execute("SELECT email, firma_id FROM konten").fetchall()
        assert [zeile["email"] for zeile in zeilen] == [f"inhaber@{kurz}.test"]
        assert {zeile["firma_id"] for zeile in zeilen} == {firma}


def test_jede_firma_sieht_nur_sich_selbst_in_firmen(zwei_firmen):
    with firmen_verbindung(zwei_firmen["nord"]) as verbindung:
        zeilen = verbindung.execute("SELECT id FROM firmen").fetchall()
    assert [zeile["id"] for zeile in zeilen] == [zwei_firmen["nord"]]


def test_gezielte_suche_nach_fremden_daten_findet_nichts(zwei_firmen):
    with firmen_verbindung(zwei_firmen["nord"]) as verbindung:
        fremd = verbindung.execute(
            "SELECT * FROM konten WHERE firma_id = %s OR email = 'inhaber@sued.test'",
            (zwei_firmen["sued"],),
        ).fetchall()
    assert fremd == []


def test_fremde_daten_lassen_sich_nicht_aendern_oder_loeschen(zwei_firmen):
    with firmen_verbindung(zwei_firmen["nord"]) as verbindung:
        geaendert = verbindung.execute("UPDATE konten SET name = 'gekapert' WHERE email = 'inhaber@sued.test'")
        geloescht = verbindung.execute("DELETE FROM konten WHERE email = 'inhaber@sued.test'")
        assert geaendert.rowcount == 0
        assert geloescht.rowcount == 0
    with firmen_verbindung(zwei_firmen["sued"]) as verbindung:
        assert verbindung.execute("SELECT name FROM konten").fetchone()["name"] == "Inhaber sued"


def test_daten_lassen_sich_nicht_in_fremde_firma_schreiben(zwei_firmen):
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        with firmen_verbindung(zwei_firmen["nord"]) as verbindung:
            verbindung.execute(
                "INSERT INTO konten (firma_id, email, name, rolle, passwort_hash) "
                "VALUES (%s, 'spion@nord.test', 'Spion', 'mitarbeiter', 'x')",
                (zwei_firmen["sued"],),
            )


def test_eigenes_konto_laesst_sich_nicht_in_fremde_firma_verschieben(zwei_firmen):
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        with firmen_verbindung(zwei_firmen["nord"]) as verbindung:
            verbindung.execute("UPDATE konten SET firma_id = %s", (zwei_firmen["sued"],))


def test_firma_kann_eigenen_status_nicht_aendern(zwei_firmen):
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        with firmen_verbindung(zwei_firmen["nord"]) as verbindung:
            verbindung.execute("UPDATE firmen SET status = 'aktiv', laeuft_ab_am = NULL")


def test_unbekannte_firma_sieht_nichts(zwei_firmen):
    with firmen_verbindung(uuid.uuid4()) as verbindung:
        for tabelle in ("firmen",) + TABELLEN_MIT_FIRMA:
            assert verbindung.execute(f"SELECT count(*) AS n FROM {tabelle}").fetchone()["n"] == 0


def test_firmenkennung_laesst_sich_nicht_unterschieben(zwei_firmen):
    with pytest.raises(ValueError):
        with firmen_verbindung("x' OR '1'='1"):
            pass


def test_trennung_gilt_nach_dem_block_nicht_weiter(zwei_firmen):
    """Die nächste Anfrage erbt nichts von der vorigen."""
    with firmen_verbindung(zwei_firmen["nord"]):
        pass
    with firmen_verbindung(zwei_firmen["sued"]) as verbindung:
        assert verbindung.execute("SELECT email FROM konten").fetchone()["email"] == "inhaber@sued.test"


def test_alle_tabellen_haben_zeilenschutz(db):
    """Sicherheitsnetz an der echten Datenbank, zusätzlich zum Prüfprogramm."""
    from server.kern.datenbank import system_verbindung

    with system_verbindung() as verbindung:
        offen = verbindung.execute(
            "SELECT relname FROM pg_class WHERE relkind = 'r' AND relnamespace = 'public'::regnamespace "
            "AND NOT (relrowsecurity AND relforcerowsecurity) AND relname <> 'schema_stand'"
        ).fetchall()
    assert offen == []
