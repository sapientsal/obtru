import pytest

from server.sprache import lage


def test_lage_speichern_lesen_ueberschreiben(personen):
    wer = personen["nord_inhaber"]
    assert lage.lies(wer) == ""
    lage.speichere(wer, "Erste Fassung")
    lage.speichere(wer, "Zweite Fassung")
    assert lage.lies(wer) == "Zweite Fassung"


def test_lage_ist_persoenlich_und_nach_firmen_getrennt(personen):
    lage.speichere(personen["nord_inhaber"], "Nur für mich")
    assert lage.lies(personen["nord_mitarbeiter"]) == ""
    assert lage.lies(personen["sued_inhaber"]) == ""


def test_lage_loeschen(personen):
    wer = personen["nord_inhaber"]
    lage.speichere(wer, "Text")
    lage.loesche(wer)
    assert lage.lies(wer) == ""


def test_zu_lange_lage_wird_abgelehnt(personen):
    with pytest.raises(ValueError):
        lage.speichere(personen["nord_inhaber"], "x" * 6001)
