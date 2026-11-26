import pytest

from server.werkzeuge.form import Werkzeug


def baue(**aenderung):
    werte = dict(name="probe_lesen", beschreibung="Liest etwas", art="lesen", braucht_freigabe=False,
                 ausfuehren=lambda kontext, eingabe: {}, titel=lambda eingabe: "Probe")
    return Werkzeug(**{**werte, **aenderung})


def test_gueltiges_werkzeug():
    assert baue().name == "probe_lesen"


def test_was_ausfuehrt_braucht_immer_eine_freigabe():
    with pytest.raises(ValueError, match="braucht deshalb eine Freigabe"):
        baue(art="ausfuehren", braucht_freigabe=False)
    assert baue(art="ausfuehren", braucht_freigabe=True).braucht_freigabe


@pytest.mark.parametrize("aenderung", [{"name": "Mail Senden"}, {"name": "x"}, {"beschreibung": " "}, {"art": "loeschen"}])
def test_falsche_form_wird_abgelehnt(aenderung):
    with pytest.raises(ValueError):
        baue(**aenderung)
