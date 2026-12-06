import pytest

from server.kern import einstellungen


def test_datenbank_adresse_fehlt(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError):
        einstellungen.datenbank_adresse()


def test_demo_anmeldung_ist_normal_aus(monkeypatch):
    monkeypatch.delenv("DEMO_ANMELDUNG", raising=False)
    assert einstellungen.demo_anmeldung() is False
    monkeypatch.setenv("DEMO_ANMELDUNG", "ja")
    assert einstellungen.demo_anmeldung() is True
