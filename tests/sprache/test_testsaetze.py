import pytest

from server.sprache import testsaetze

TON = bytes(6400)   # 0,2 Sekunden


def test_liste_ist_gross_genug_und_deckt_alle_arten_ab():
    saetze = testsaetze.saetze()
    assert len(saetze) >= 20
    assert [s["nr"] for s in saetze] == list(range(1, len(saetze) + 1))
    assert {s["erwartet"] for s in saetze} == set(testsaetze.ERWARTUNGEN)
    assert len({s["text"] for s in saetze}) == len(saetze)


def test_aufnahme_speichern_ersetzen_lesen_loeschen(personen):
    wer = personen["nord_inhaber"]
    assert not any(s["aufgenommen"] for s in testsaetze.uebersicht(wer))
    testsaetze.speichere_aufnahme(wer, 2, TON)
    testsaetze.speichere_aufnahme(wer, 2, TON + TON + b"\x01")     # ersetzt, ungerades Byte fällt weg
    stand = {s["nr"]: s for s in testsaetze.uebersicht(wer)}
    assert stand[2]["aufgenommen"] and stand[2]["sekunden"] == 0.4 and not stand[1]["aufgenommen"]
    assert testsaetze.lies_aufnahme(wer, 2) == TON + TON
    assert testsaetze.lies_aufnahme(wer, 1) is None
    assert testsaetze.loesche_aufnahmen(wer) == 1


def test_aufnahmen_sind_persoenlich_und_nach_firmen_getrennt(personen):
    testsaetze.speichere_aufnahme(personen["nord_inhaber"], 1, TON)
    assert testsaetze.lies_aufnahme(personen["nord_mitarbeiter"], 1) is None
    assert testsaetze.lies_aufnahme(personen["sued_inhaber"], 1) is None


def test_unbekannter_satz_zu_kurz_und_zu_lang(personen):
    wer = personen["nord_inhaber"]
    for nr, ton in ((999, TON), (1, b"\x00" * 100), (1, bytes(testsaetze.MAX_BYTES + 2))):
        with pytest.raises(ValueError):
            testsaetze.speichere_aufnahme(wer, nr, ton)
