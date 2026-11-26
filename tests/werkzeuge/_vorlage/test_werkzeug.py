import uuid

import pytest

from server.werkzeuge._vorlage.werkzeug import WERKZEUG, ausfuehren, titel
from server.werkzeuge.tuer import Kontext

KONTEXT = Kontext(uuid.uuid4(), uuid.uuid4())


def test_form_der_vorlage():
    assert WERKZEUG.art == "ausfuehren" and WERKZEUG.braucht_freigabe


def test_ausfuehren_gibt_den_text_zurueck():
    assert ausfuehren(KONTEXT, {"text": " Hallo "}) == {"gesendet": "Hallo"}


def test_fehlender_oder_zu_langer_text_wird_abgelehnt():
    for eingabe in ({}, {"text": "x" * 501}):
        with pytest.raises(ValueError):
            ausfuehren(KONTEXT, eingabe)


def test_titel_fuer_die_freigabe():
    assert titel({"text": "Hallo"}) == "Probe-Nachricht: „Hallo“"
