import uuid

from server.post import tuer as post
from server.werkzeuge.mail import werkzeug
from server.werkzeuge.tuer import Kontext


def test_fuehrt_aus_und_braucht_deshalb_eine_freigabe():
    assert werkzeug.WERKZEUG.name == "mail_senden" and werkzeug.WERKZEUG.art == "ausfuehren" and werkzeug.WERKZEUG.braucht_freigabe


def test_titel_sagt_genau_was_hinausgeht():
    assert werkzeug.titel({"an": "Herr Brandt", "betreff": "AW: Vertrag"}) == "Mail an Herr Brandt: „AW: Vertrag“"
    assert werkzeug.titel({}) == "Mail an unbekannt: „ohne Betreff“"


def test_ausfuehren_sendet_den_entwurf_der_eingabe(monkeypatch):
    gesehen, kontext, nummer = [], Kontext(uuid.uuid4(), uuid.uuid4()), uuid.uuid4()

    async def sende_entwurf(konto, entwurf_id):
        gesehen.append((konto, entwurf_id))
        return {"an": ["a@b.de"], "betreff": "x"}

    monkeypatch.setattr(post, "sende_entwurf", sende_entwurf)
    assert werkzeug.ausfuehren(kontext, {"entwurf": str(nummer)}) == {"an": ["a@b.de"], "betreff": "x"}
    assert gesehen == [({"id": kontext.konto_id, "firma_id": kontext.firma_id}, nummer)]
