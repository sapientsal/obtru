import pytest

from server.anbindungen import verbindung
from server.kern import datenbank, tresor

MARKEN = {"zugang": "zu-123", "erneuerung": "er-456", "laeuft_ab": 2000000000.0}


@pytest.fixture(autouse=True)
def schluessel(monkeypatch):
    monkeypatch.setenv("OBTRU_TRESOR_SCHLUESSEL", tresor.neuer_schluessel())


def test_marken_liegen_verschluesselt_und_gehoeren_der_person(personen):
    chef, mitarbeiter = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    verbindung.speichere(chef, "outlook", "Salem", "salem@unfold.test", MARKEN)
    with datenbank.system_verbindung() as roh:
        gespeichert = roh.execute("SELECT marken FROM verbindungen").fetchone()["marken"]
    assert "zu-123" not in gespeichert and "er-456" not in gespeichert
    assert verbindung.marken(chef, "outlook") == MARKEN
    assert verbindung.marken(mitarbeiter, "outlook") is None and verbindung.marken(personen["sued_inhaber"], "outlook") is None
    stand = verbindung.stand(chef)["outlook"]
    assert (stand["email"], stand["status"], stand["zuletzt_abgerufen_am"]) == ("salem@unfold.test", "verbunden", None) and "marken" not in stand
    assert verbindung.stand(mitarbeiter) == {}


def test_melden_erneuern_und_trennen(personen):
    chef = personen["nord_inhaber"]
    verbindung.speichere(chef, "outlook", "Salem", "salem@unfold.test", MARKEN)
    verbindung.melde(chef, "outlook", abgerufen=True)
    assert verbindung.stand(chef)["outlook"]["zuletzt_abgerufen_am"] is not None
    verbindung.melde(chef, "outlook", "Anmeldung gilt nicht mehr")
    assert (verbindung.stand(chef)["outlook"]["status"], verbindung.stand(chef)["outlook"]["fehler"]) == ("fehler", "Anmeldung gilt nicht mehr")
    verbindung.setze_marken(chef, "outlook", {**MARKEN, "zugang": "neu"})
    assert verbindung.marken(chef, "outlook")["zugang"] == "neu"
    verbindung.speichere(chef, "outlook", "Salem", "neu@unfold.test", MARKEN)             # neu verbinden räumt den Fehler weg
    assert (verbindung.stand(chef)["outlook"]["status"], verbindung.stand(chef)["outlook"]["email"]) == ("verbunden", "neu@unfold.test")
    assert not verbindung.trenne(personen["nord_mitarbeiter"], "outlook")
    assert verbindung.trenne(chef, "outlook") and verbindung.marken(chef, "outlook") is None and not verbindung.trenne(chef, "outlook")
