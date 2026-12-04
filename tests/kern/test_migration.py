import pytest

from server.kern import datenbank, migration


def test_reihenfolge_nach_nummer():
    namen = [datei.name for datei in migration.tabellen_dateien()]
    assert namen == sorted(namen)
    assert namen[0] == migration.STAND_DATEI


def test_zweites_einspielen_aendert_nichts(db):
    with datenbank.system_verbindung() as verbindung:
        assert migration.spiele_ein(verbindung) == []


def test_ohne_verwaltungsrechte_wird_abgebrochen(db):
    with datenbank.system_verbindung() as verbindung:
        verbindung.execute("SET LOCAL ROLE obtru_app")
        with pytest.raises(RuntimeError):
            migration.pruefe_rechte(verbindung)
        verbindung.rollback()
