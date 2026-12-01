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


def test_mehrere_postfaecher_je_dienst(personen):
    """Entscheidung 044: Das erste ist das Hauptpostfach; weitere haben ein eigenes Fach; trennt man das erste, rückt eines nach."""
    chef, kollege = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    assert verbindung.fach_fuer(chef, "outlook", "a@firma.test", weiteres=True) == ""              # ohne Hauptpostfach wird es das erste
    verbindung.speichere(chef, "outlook", "Salem", "a@firma.test", MARKEN)
    assert verbindung.fach_fuer(chef, "outlook", "A@Firma.test", weiteres=True) == ""              # dieselbe Adresse: dasselbe Fach
    assert verbindung.fach_fuer(chef, "outlook", "b@firma.test", weiteres=False) == ""             # ohne „weiteres“ ersetzt es das erste
    zweites = verbindung.fach_fuer(chef, "outlook", "b@firma.test", weiteres=True)
    assert zweites and zweites != verbindung.fach_fuer(chef, "outlook", "b@firma.test", weiteres=True)
    verbindung.speichere(chef, "outlook", "Salem privat", "b@firma.test", {**MARKEN, "zugang": "zwei"}, zweites, "  Privat  ")
    verbindung.speichere(chef, "gmail", "", "c@gmail.com", {"passwort": "x"})
    verbindung.speichere(chef, "portal_crm", "CRM", "salem", {"zustand": {}})
    faecher = verbindung.postfaecher(chef)
    assert [(f["adapter"], f["email"], f["bezeichnung"]) for f in faecher] == [("outlook", "a@firma.test", ""), ("outlook", "b@firma.test", "Privat"), ("gmail", "c@gmail.com", "")]
    assert verbindung.postfaecher(kollege) == [] and verbindung.stand(chef)["outlook"]["email"] == "a@firma.test" and set(verbindung.stand(chef)) == {"outlook", "gmail", "portal_crm"}
    assert verbindung.marken(chef, "outlook")["zugang"] == "zu-123" and verbindung.marken(chef, "outlook", zweites)["zugang"] == "zwei"
    verbindung.melde(chef, "outlook", "gestört", fach=zweites)
    assert verbindung.postfach(chef, faecher[1]["id"])["status"] == "fehler" and verbindung.stand(chef)["outlook"]["status"] == "verbunden"
    assert verbindung.benenne(chef, faecher[1]["id"], privat=True) and not verbindung.benenne(kollege, faecher[1]["id"], "Fremd")
    assert verbindung.postfach(chef, faecher[1]["id"])["privat"] is True and verbindung.postfach(chef, faecher[1]["id"])["bezeichnung"] == "Privat"
    assert not verbindung.benenne(chef, verbindung.stand(chef)["portal_crm"]["id"], "Kein Postfach")
    assert verbindung.trenne(chef, "outlook") and verbindung.stand(chef)["outlook"]["email"] == "b@firma.test"     # das zweite rückt nach
    assert verbindung.marken(chef, "outlook")["zugang"] == "zwei" and verbindung.marken(chef, "outlook", zweites) is None
    for nummer in range(verbindung.HOECHSTENS_JE_DIENST - 1):
        verbindung.speichere(chef, "outlook", "", f"x{nummer}@firma.test", MARKEN, f"f{nummer}")
    with pytest.raises(verbindung.ZuViele):
        verbindung.fach_fuer(chef, "outlook", "zuviel@firma.test", weiteres=True)
