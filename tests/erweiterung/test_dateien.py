import pytest

from server.erweiterung import dateien


def test_belege_gehoeren_nur_der_person(personen):
    chef, kollege = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    nummer = dateien.speichere(chef, "Booking: Aurich 9.–13. Nov / 500,40 €", "application/pdf", b"%PDF-1.7 beleg", "https://secure.booking.com/x", "Bestätigung")
    eintrag = dateien.liste(chef)[0]
    assert (eintrag["name"], eintrag["typ"], eintrag["groesse"]) == ("Booking Aurich 9.–13. Nov 500,40.pdf", "application/pdf", 14) and "inhalt" not in eintrag
    assert bytes(dateien.hole(chef, nummer)["inhalt"]) == b"%PDF-1.7 beleg"
    assert dateien.liste(kollege) == [] and dateien.hole(kollege, nummer) is None and dateien.liste(personen["sued_inhaber"]) == []
    assert dateien.loesche(kollege, nummer) is False and dateien.loesche(chef, nummer) is True and dateien.liste(chef) == []


def test_grenzen(personen, monkeypatch):
    chef = personen["nord_inhaber"]
    for name, typ, inhalt in (("x", "text/html", b"a"), ("x", "application/pdf", b""), ("x", "image/png", b"a" * (dateien.HOECHSTENS_BYTES + 1))):
        with pytest.raises(ValueError):
            dateien.speichere(chef, name, typ, inhalt)
    assert dateien.dateiname("  ", "image/jpeg") == "Beleg.jpg" and dateien.dateiname("a/b\\c:d", "image/png") == "a b c d.png"
    monkeypatch.setattr(dateien, "HOECHSTENS", 2)
    for nr in range(3):
        dateien.speichere(chef, f"Beleg {nr}", "image/png", b"bild")
    assert len(dateien.liste(chef)) == 2                       # der älteste fällt weg
