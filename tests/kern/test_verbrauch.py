from datetime import date

from server.kern import firmen, verbrauch


def test_bewertung():
    assert verbrauch.bewerte(50, None) == "frei"
    assert verbrauch.bewerte(79, 100) == "frei"
    assert verbrauch.bewerte(80, 100) == "warnung"
    assert verbrauch.bewerte(100, 100) == "erreicht"


def test_buchen_zaehlt_im_monat_zusammen(db):
    firma = firmen.lege_firma_an("Beispiel GmbH", grenze_sprachminuten=10, grenze_ki_aufrufe=100)
    tag = date(2026, 11, 26)
    verbrauch.buche(firma, sprachminuten=4.5, ki_aufrufe=10, kosten_mikro=300000, heute=tag)
    verbrauch.buche(firma, sprachminuten=4, heute=tag)
    stand = verbrauch.stand(firma, tag)
    assert stand["sprachminuten"] == {"wert": 8.5, "grenze": 10, "bewertung": "warnung"}
    assert stand["ki_aufrufe"]["bewertung"] == "frei"
    assert stand["kosten_cent"] == {"wert": 30.0, "grenze": None, "bewertung": "frei"}
    assert not verbrauch.grenze_erreicht(firma, "sprachminuten", tag)
    verbrauch.buche(firma, sprachminuten=2, heute=tag)
    assert verbrauch.grenze_erreicht(firma, "sprachminuten", tag)


def test_neuer_monat_beginnt_bei_null(db):
    firma = firmen.lege_firma_an("Beispiel GmbH", grenze_ki_aufrufe=5)
    verbrauch.buche(firma, ki_aufrufe=5, heute=date(2026, 11, 30))
    assert verbrauch.stand(firma, date(2026, 12, 1))["ki_aufrufe"]["wert"] == 0


def test_verbrauch_ist_nach_firmen_getrennt(db):
    a = firmen.lege_firma_an("A")
    b = firmen.lege_firma_an("B")
    verbrauch.buche(a, ki_aufrufe=7)
    assert verbrauch.stand(b)["ki_aufrufe"]["wert"] == 0
