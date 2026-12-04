import pytest

from server.angebote import lesen
from tests.angebote.listen import einzelfahrzeuge, posten


def test_einzelne_fahrzeuge_mit_leerzeilen_darueber():
    fahrzeuge = lesen.lies(einzelfahrzeuge(), "Lieferant_KW45_A250e_PHEV_used.xlsx")
    assert len(fahrzeuge) == 2
    erstes = fahrzeuge[0]
    assert (erstes["fin"], erstes["marke"], erstes["modell"], erstes["km"], erstes["jahr"], erstes["preis"], erstes["schaden"], erstes["stueck"]) == (
        "WTEST000000000001", "Mercedes-Benz", "A 250 e", 14915.0, 2026, 26500.0, 1000.0, 1)
    assert fahrzeuge[1]["preis"] == 27800.0 and "schaden" not in fahrzeuge[1]
    zusammen = lesen.fasse_zusammen(fahrzeuge, "Lieferant_KW45_A250e_PHEV_used.xlsx")
    assert (zusammen["stueck"], zusammen["kw"], zusammen["marken"], zusammen["laender"], zusammen["preis_von"], zusammen["preis_bis"]) == (
        2, 45, {"Mercedes-Benz": 2}, {"Spain": 2}, 26500.0, 27800.0)


def test_posten_mit_stueckzahl():
    fahrzeuge = lesen.lies(posten(), "KW46_Opel_Corsa_used.xlsx")
    assert [f["stueck"] for f in fahrzeuge] == [32, 44] and fahrzeuge[0]["bedingungen"] == "No COC"
    zusammen = lesen.fasse_zusammen(fahrzeuge, "KW46_Opel_Corsa_used.xlsx")
    assert (zusammen["stueck"], zusammen["zeilen"], zusammen["modelle"], zusammen["jahr_von"], zusammen["jahr_bis"], zusammen["kw"]) == (
        76, 2, {"Corsa 1.2 100hp GS": 44, "Corsa 1.2 75 EDITION": 32}, 2023, 2025, 46)


def test_csv_und_deutsche_spaltennamen():
    text = "Marke;Modell;Kilometer;Erstzulassung;Preis\nVW;Golf;12.500;03/2024;19.990,00\nVW;Polo;8000;2025;14.500\n".encode()
    fahrzeuge = lesen.lies(text, "liste.csv")
    assert [(f["modell"], f["km"], f["jahr"], f["preis"]) for f in fahrzeuge] == [("Golf", 12500.0, 2024, 19990.0), ("Polo", 8000.0, 2025, 14500.0)]


def test_zahlen_und_was_nicht_geht():
    assert lesen._zahl("1.234,50 €") == 1234.5 and lesen._zahl("1,234.50") == 1234.5 and lesen._zahl("12,5") == 12.5
    assert lesen._zahl("2.776 €") == 2776.0 and lesen._zahl("") is None and lesen._zahl(7) == 7.0
    assert lesen._zahl("1.234.567") == 1234567.0 and lesen._zahl("12.5") == 12.5 and lesen._zahl("-299 €") == -299.0
    assert lesen.kalenderwoche("2trde_KW47_x.xlsx") == 47 and lesen.kalenderwoche("liste.xlsx") is None
    with pytest.raises(ValueError, match="xlsx"):
        lesen.lies(b"alt", "liste.xls")
    with pytest.raises(ValueError, match="nicht als Excel"):
        lesen.lies(b"kaputt", "liste.xlsx")
    with pytest.raises(ValueError, match="keine Fahrzeugliste"):
        lesen.lies("Name;Telefon\nMax;123\n".encode(), "kontakte.csv")
