from server.anbindungen import verbindung
from server.post import ablage, entwuerfe, senden, tuer
from tests.post.hilfe import mail, verbinde


def test_tuer_stellt_das_noetige_bereit():
    assert all(hasattr(tuer, name) for name in tuer.__all__)


def test_beim_trennen_verschwindet_nur_was_zu_diesem_postfach_gehoert(personen, mit_vorlage, monkeypatch):
    chef = personen["nord_inhaber"]
    assert not tuer.verbunden(chef)
    haupt = verbinde(monkeypatch, chef)
    privat = verbinde(monkeypatch, chef, email="salem@privat.test", fach="zwei", bezeichnung="Privat", privat=True)
    gmail = verbinde(monkeypatch, chef, "gmail", "ich@gmail.com", lesen=True)
    assert tuer.verbunden(chef) and not tuer.verbunden(personen["nord_mitarbeiter"])
    ablage.speichere_mails(chef, [mail("m1", offen=True)], haupt["id"])
    ablage.speichere_mails(chef, [mail("p1", offen=True)], privat["id"])
    ablage.speichere_mails(chef, [mail("gmail:eingang:7")], gmail["id"])
    antwort_privat = entwuerfe.lege_an(chef, "", entwuerfe.bezugsmail(chef, next(m["id"] for m in ablage.warten_auf_mich(chef) if m["verbindung_id"] == privat["id"])), ["a@b.de"], "A")
    neu_haupt = entwuerfe.lege_an(chef, "", None, ["c@d.de"], "C")
    entwuerfe.ist_fertig(chef, antwort_privat, "AW", "Text", [])
    senden.beantrage(chef, antwort_privat)
    tuer.bei_trennen(chef, "anderer_adapter", haupt["id"])
    tuer.bei_trennen(chef, "outlook")                                                    # ohne Nummer geschieht nichts
    assert ablage.bekannte(chef, ["m1", "p1", "gmail:eingang:7"]) == {"m1", "p1", "gmail:eingang:7"}
    tuer.bei_trennen(chef, "outlook", privat["id"])
    assert ablage.bekannte(chef, ["m1", "p1", "gmail:eingang:7"]) == {"m1", "gmail:eingang:7"}
    assert entwuerfe.hole(chef, antwort_privat) is None and entwuerfe.hole(chef, neu_haupt)["status"] == "wird_geschrieben"   # verworfen heißt gelöscht
    tuer.bei_trennen(chef, "gmail_postfach", gmail["id"])                                # das Lesen von Gmail ausgeschaltet
    assert ablage.bekannte(chef, ["m1", "gmail:eingang:7"]) == {"m1"}
    tuer.bei_trennen(chef, "outlook", haupt["id"])
    assert ablage.bekannte(chef, ["m1"]) == set() and entwuerfe.hole(chef, neu_haupt) is None
    assert verbindung.postfaecher(chef)                                                  # die Verbindung selbst löscht erst die Anbindung
