from uuid import uuid4

from server.anbindungen import tuer as anbindungen
from server.post import faecher
from tests.post.hilfe import verbinde


async def test_welches_postfach_fuer_mail_und_entwurf(personen, monkeypatch):
    chef = personen["nord_inhaber"]
    assert faecher.alle(chef) == [] and faecher.haupt(chef) is None and faecher.fuer_entwurf(chef, {"bezug_fremd_id": ""}) is None
    privat = verbinde(monkeypatch, chef, email="salem@privat.test", bezeichnung="Privat", privat=True)        # das Hauptpostfach ist hier privat
    firma = verbinde(monkeypatch, chef, email="salem@unfold.test", fach="zwei")
    gmail = verbinde(monkeypatch, chef, "gmail", "ich@gmail.com")                                             # nur für Angebote: kein Postfach
    lesbar = verbinde(monkeypatch, chef, "gmail", "liste@gmail.com", fach="drei", bezeichnung="Listen", lesen=True)
    eigene = faecher.alle(chef)
    assert [f["email"] for f in eigene] == ["salem@privat.test", "salem@unfold.test", "liste@gmail.com"] and gmail["id"] not in [f["id"] for f in eigene]
    assert faecher.haupt(chef)["id"] == firma["id"]                                                           # neue Mails nicht aus dem privaten
    assert (faecher.name(privat), faecher.name(firma), faecher.name({"bezeichnung": "", "email": "", "adapter": "gmail"})) == ("Privat", "salem@unfold.test", "Gmail")
    assert faecher.kuerzel(privat) == "" and faecher.kuerzel(lesbar) == "@" + lesbar["id"].hex[:8]
    assert faecher.fuer_mail(chef, {"fremd_id": "AAMk", "verbindung_id": firma["id"]})["id"] == firma["id"]
    assert faecher.fuer_mail(chef, {"fremd_id": "AAMk", "verbindung_id": None})["id"] == privat["id"]         # Älteres: das Hauptpostfach des Dienstes
    assert faecher.fuer_mail(chef, {"fremd_id": "gmail:eingang:8", "verbindung_id": None}) is None             # das Haupt-Gmail wird nicht gelesen
    assert faecher.fuer_mail(chef, None) is None and faecher.nach_id(chef, uuid4()) is None
    assert faecher.fuer_entwurf(chef, {"bezug_fremd_id": "", "verbindung_id": lesbar["id"]})["id"] == lesbar["id"]
    assert faecher.fuer_entwurf(chef, {"bezug_fremd_id": "", "verbindung_id": None})["id"] == firma["id"]
    assert faecher.fuer_entwurf(chef, {"bezug_fremd_id": "AAMk", "verbindung_id": privat["id"]})["id"] == privat["id"]
    beschriftet = faecher.beschrifte(chef, [{"verbindung_id": privat["id"]}, {"verbindung_id": firma["id"]}, {"verbindung_id": None}])
    assert [(e["postfach"], e["privat"]) for e in beschriftet] == [("Privat", True), ("salem@unfold.test", False), ("", False)]
    gerufen = []

    async def zugang(konto, fach=""):
        gerufen.append(fach)
        return "zu"

    monkeypatch.setattr(anbindungen, "outlook_zugang", zugang)
    assert await faecher.outlook_zugang(chef, firma) == "zu" and await faecher.outlook_zugang(chef, lesbar) is None and await faecher.outlook_zugang(chef, None) is None
    assert gerufen == ["zwei"]


def test_mit_einem_postfach_steht_kein_name_an_den_mails(personen, monkeypatch):
    chef = personen["nord_inhaber"]
    einziges = verbinde(monkeypatch, chef)
    assert faecher.beschrifte(chef, [{"verbindung_id": einziges["id"]}]) == [{"verbindung_id": einziges["id"], "postfach": "", "privat": False}]
