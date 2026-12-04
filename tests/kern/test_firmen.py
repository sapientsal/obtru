from datetime import date

import pytest

from server.kern import firmen


def test_firma_anlegen_und_lesen(db):
    firma = firmen.lege_firma_an("Beispiel GmbH", "demo", date(2027, 1, 1), grenze_sprachminuten=30)
    gelesen = firmen.lies_firma(firma)
    assert gelesen["name"] == "Beispiel GmbH"
    assert gelesen["status"] == "demo"
    assert gelesen["grenze_sprachminuten"] == 30
    assert gelesen["grenze_ki_aufrufe"] is None


def test_status_setzen(db):
    firma = firmen.lege_firma_an("Beispiel GmbH")
    firmen.setze_status(firma, "gesperrt")
    assert firmen.lies_firma(firma)["status"] == "gesperrt"
    with pytest.raises(ValueError):
        firmen.setze_status(firma, "kaputt")
