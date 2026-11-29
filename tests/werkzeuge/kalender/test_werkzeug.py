import uuid

from server.termine import tuer as termine
from server.werkzeuge.kalender import werkzeug
from server.werkzeuge.tuer import Kontext


def test_fuehrt_aus_und_braucht_deshalb_eine_freigabe():
    assert werkzeug.WERKZEUG.name == "termin_eintragen" and werkzeug.WERKZEUG.art == "ausfuehren" and werkzeug.WERKZEUG.braucht_freigabe


def test_titel_sagt_genau_was_im_kalender_geschieht():
    assert werkzeug.titel({"aktion": "absagen", "titel": "Jour fixe", "wann": "Donnerstag, 3.12., 09:00 bis 10:00 Uhr"}) == \
        "Termin absagen: „Jour fixe“, Donnerstag, 3.12., 09:00 bis 10:00 Uhr"
    assert werkzeug.titel({"aktion": "anlegen", "titel": "X", "wann": "Fr", "teilnehmer": ["a@b.de"]}).endswith(", Einladung an a@b.de")


def test_ausfuehren_traegt_den_vorschlag_ein(monkeypatch):
    gesehen, kontext, nummer = [], Kontext(uuid.uuid4(), uuid.uuid4()), uuid.uuid4()

    async def fuehre_aus(konto, vorschlag_id):
        gesehen.append((konto, vorschlag_id))
        return {"aktion": "anlegen"}

    monkeypatch.setattr(termine, "fuehre_aus", fuehre_aus)
    assert werkzeug.ausfuehren(kontext, {"vorschlag": str(nummer)}) == {"aktion": "anlegen"}
    assert gesehen == [({"id": kontext.konto_id, "firma_id": kontext.firma_id}, nummer)]
