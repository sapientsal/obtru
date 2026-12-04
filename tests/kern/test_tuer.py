from server.kern import tuer
from server.kern.datenbank import system_verbindung


def test_ohne_datenbank_startet_der_server_trotzdem(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert tuer.datenbank_vorhanden() is False
    tuer.starte()


def test_start_legt_demo_konten_nur_in_der_test_umgebung_an(db, monkeypatch):
    monkeypatch.delenv("DEMO_ANMELDUNG", raising=False)
    tuer.starte()
    with system_verbindung() as verbindung:
        assert verbindung.execute("SELECT count(*) AS n FROM konten").fetchone()["n"] == 0
    monkeypatch.setenv("DEMO_ANMELDUNG", "1")
    tuer.starte()
    with system_verbindung() as verbindung:
        assert verbindung.execute("SELECT count(*) AS n FROM konten").fetchone()["n"] == 12
