from datetime import date

from server.kern import datenbank
from server.post import ablage
from tests.post.hilfe import mail, termin


def test_mails_gehoeren_der_person_und_werden_nicht_doppelt_gespeichert(personen):
    chef, mitarbeiter = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    assert ablage.neueste_zeit(chef) is None and ablage.bekannte(chef, []) == set()
    assert ablage.speichere_mails(chef, [mail("m1"), mail("m2", art="erfunden")]) == 2
    assert ablage.speichere_mails(chef, [mail("m2"), mail("m3")]) == 1
    assert ablage.bekannte(chef, ["m1", "m3", "m9"]) == {"m1", "m3"} and ablage.neueste_zeit(chef) is not None
    assert ablage.bekannte(mitarbeiter, ["m1"]) == set() and ablage.bekannte(personen["sued_inhaber"], ["m1"]) == set()
    with datenbank.system_verbindung() as roh:
        zeile = roh.execute("SELECT * FROM post_mails WHERE fremd_id = 'm2'").fetchone()
    assert zeile["art"] == "unklar" and "vorschau" not in zeile              # der Text der Mail wird nicht gespeichert


def test_offene_antworten_in_beide_richtungen(personen):
    chef = personen["nord_inhaber"]
    ablage.speichere_mails(chef, [
        mail("frage", faden="f1", vor_tagen=3, offen=True, betreff="Vertrag"),
        mail("beantwortet", faden="f2", vor_tagen=3, offen=True), mail("meine_antwort", "gesendet", faden="f2", vor_tagen=2),
        mail("newsletter", vor_tagen=1),
        mail("meine_frage", "gesendet", faden="f3", vor_tagen=5, offen=True, betreff="Preisliste", an=["tim@unfold.test"]),
        mail("frisch_gefragt", "gesendet", faden="f4", vor_tagen=0.5, offen=True),
        mail("gefragt_und_antwort_kam", "gesendet", faden="f5", vor_tagen=6, offen=True), mail("antwort", faden="f5", vor_tagen=4),
    ])
    assert [m["betreff"] for m in ablage.warten_auf_mich(chef)] == ["Vertrag"]
    assert [m["betreff"] for m in ablage.ich_warte_auf(chef)] == ["Preisliste"]          # die frische Frage zählt noch nicht
    assert ablage.warten_auf_mich(personen["nord_mitarbeiter"]) == []


def test_alte_mails_fallen_heraus_und_trennen_loescht_nur_das_eigene_postfach(personen, monkeypatch):
    from tests.post.hilfe import verbinde
    chef = personen["nord_inhaber"]
    haupt, zweites = verbinde(monkeypatch, chef), verbinde(monkeypatch, chef, email="vertrieb@unfold.test", fach="zwei")
    ablage.speichere_mails(chef, [mail("alt", vor_tagen=40), mail("neu")], haupt["id"])
    ablage.speichere_mails(chef, [mail("ohne-eintrag")])                                  # Älteres, noch ohne Postfach
    ablage.speichere_mails(chef, [mail("vertrieb")], zweites["id"])
    assert ablage.bekannte(chef, ["alt", "neu", "vertrieb"]) == {"neu", "vertrieb"}
    assert ablage.neueste_zeit(chef, zweites["id"]) is not None and ablage.neueste_zeit(chef, haupt["id"]) is not None
    ablage.ersetze_termine(chef, [termin("t1", "2026-11-27T10:00:00", "2026-11-27T11:00:00")], haupt["id"])
    ablage.ersetze_termine(chef, [termin("t2", "2026-11-27T12:00:00", "2026-11-27T13:00:00", "Vertriebsrunde")], zweites["id"])
    assert [t["titel"] for t in ablage.termine(chef, date(2026, 11, 27))] == ["Jour fixe", "Vertriebsrunde"]
    ablage.ersetze_termine(chef, [], haupt["id"])                                          # ein Kalender leert den anderen nicht
    assert [t["titel"] for t in ablage.termine(chef, date(2026, 11, 27))] == ["Vertriebsrunde"]
    assert ablage.loesche_postfach(chef, zweites["id"], "outlook", False) == 1
    assert ablage.bekannte(chef, ["neu", "ohne-eintrag", "vertrieb"]) == {"neu", "ohne-eintrag"} and ablage.termine(chef, date(2026, 11, 27)) == []
    assert ablage.loesche_postfach(chef, haupt["id"], "outlook", True) == 2 and ablage.bekannte(chef, ["neu", "ohne-eintrag"]) == set()


def test_termine_eines_tages_und_mehrerer_tage(personen):
    chef = personen["nord_inhaber"]
    ablage.ersetze_termine(chef, [
        termin("t2", "2026-11-27T14:00:00", "2026-11-27T15:00:00", "Bank", ort="Lotharstraße", teilnehmer=["Jonas Weber"]),
        termin("t1", "2026-11-27T10:00:00", "2026-11-27T11:00:00"), termin("t3", "2026-11-28T09:00:00", "2026-11-28T09:30:00", "Samstag"),
        termin("t4", "2026-11-26T00:00:00", "2026-11-28T00:00:00", "Messe", ganztag=True),
    ])
    assert [t["titel"] for t in ablage.termine(chef, date(2026, 11, 27))] == ["Messe", "Jour fixe", "Bank"]
    assert [t["titel"] for t in ablage.termine(chef, date(2026, 11, 27), 2)] == ["Messe", "Jour fixe", "Bank", "Samstag"]
    assert ablage.termine(chef, date(2026, 11, 29)) == [] and ablage.termine(personen["nord_mitarbeiter"], date(2026, 11, 27)) == []
    ablage.ersetze_termine(chef, [])
    assert ablage.termine(chef, date(2026, 11, 27)) == []


def test_termine_holen_laesst_entwuerfe_in_ruhe(personen):
    """Bis 0.79.0 löschte jeder Abruf der Termine alle Mail-Entwürfe der Person."""
    from server.post import entwuerfe
    chef = personen["nord_inhaber"]
    nummer = entwuerfe.lege_an(chef, "Bitte antworten", None, ["a@b.de"], "A")
    ablage.ersetze_termine(chef, [])
    assert entwuerfe.hole(chef, nummer) is not None
