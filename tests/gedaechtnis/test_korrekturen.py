import pytest

from server.gedaechtnis import korrekturen
from server.kern.tuer import firmen_verbindung


def test_festhalten_auswerten_und_nur_eigene(personen):
    chef, kollege = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    assert korrekturen.halte_fest(chef, "haendler_mail", "geaendert", "Hallo Peter,", "Sehr geehrter Herr König,", "Mail an Autohaus König") == 1
    assert korrekturen.halte_fest(chef, "termin", "abgelehnt", worum="Jour fixe um 8 Uhr") == 2
    assert korrekturen.offene(kollege) == []
    offen = korrekturen.offene(chef)
    assert [(k["bereich"], k["was"]) for k in offen] == [("haendler_mail", "geaendert"), ("termin", "abgelehnt")]
    korrekturen.ausgewertet(chef, [offen[0]["id"]])
    assert len(korrekturen.offene(chef)) == 1 and korrekturen.fruehere(chef)[0]["nachher"] == "Sehr geehrter Herr König,"
    with pytest.raises(ValueError):
        korrekturen.halte_fest(chef, "mail", "unsinn")


def test_alte_korrekturen_verschwinden(personen):
    chef = personen["nord_inhaber"]
    korrekturen.halte_fest(chef, "mail", "verworfen", worum="alt")
    with firmen_verbindung(chef["firma_id"]) as verbindung:
        verbindung.execute("UPDATE gedaechtnis_korrekturen SET erstellt_am = now() - interval '100 days'")
    korrekturen.halte_fest(chef, "mail", "verworfen", worum="neu")
    assert [k["worum"] for k in korrekturen.offene(chef)] == ["neu"]
