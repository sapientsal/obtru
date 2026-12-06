import pytest

from server.kern import datenbank
from server.mitteilungen import schluessel


def test_entsteht_einmal_und_bleibt(mit_tresor):
    pem, oeffentlich = schluessel.paar()
    assert pem.startswith("-----BEGIN PRIVATE KEY-----") and len(oeffentlich) == 87
    schluessel.vergiss()
    assert schluessel.paar() == (pem, oeffentlich)                    # aus der Datenbank, nicht neu
    with datenbank.system_verbindung() as verbindung:
        zeile = verbindung.execute("SELECT privat_verschlossen FROM push_schluessel").fetchone()
    assert "PRIVATE KEY" not in zeile["privat_verschlossen"]          # nur verschlossen gespeichert


def test_ohne_tresor_keine_mitteilungen(db, monkeypatch):
    monkeypatch.delenv("OBTRU_TRESOR_SCHLUESSEL", raising=False)
    schluessel.vergiss()
    with pytest.raises(schluessel.OhneTresor):
        schluessel.paar()


def test_kontakt_ist_die_adresse_der_web_app(monkeypatch):
    monkeypatch.setenv("ERLAUBTE_HERKUNFT", "https://obtru.unfovia.com, http://localhost:4173")
    assert schluessel.kontakt() == "https://obtru.unfovia.com"
