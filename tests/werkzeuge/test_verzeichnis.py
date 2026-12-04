import pytest

from server.werkzeuge import verzeichnis
from tests.werkzeuge.test_form import baue


@pytest.fixture(autouse=True)
def aufraeumen():
    yield
    verzeichnis.lade_alle()


def test_vorlage_ist_nur_auf_wunsch_dabei():
    verzeichnis.lade_alle()
    assert verzeichnis.hole("vorlage") is None
    verzeichnis.lade_alle(mit_vorlage=True)
    assert verzeichnis.hole("vorlage").art == "ausfuehren"
    assert [w.name for w in verzeichnis.alle()] == ["mail_senden", "termin_eintragen", "vorlage"]


def test_doppelter_name_wird_abgelehnt():
    verzeichnis.lade_alle()
    verzeichnis.melde_an(baue())
    with pytest.raises(ValueError):
        verzeichnis.melde_an(baue())
