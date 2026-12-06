from datetime import UTC, date, datetime, timedelta

from server.post import ablage, vorgaenge
from tests.post.hilfe import mail

JETZT = datetime(2026, 11, 26, 10, 0, tzinfo=UTC)          # ein Donnerstag


def test_werktage_ueberspringen_das_wochenende():
    assert vorgaenge.plus_werktage(date(2026, 11, 26), 1) == date(2026, 11, 27)
    assert vorgaenge.plus_werktage(date(2026, 11, 26), 3) == date(2026, 12, 1)       # Do + 3 Werktage = Di
    assert vorgaenge.plus_werktage(date(2026, 11, 28), 1) == date(2026, 11, 30)      # Sa + 1 = Mo
    assert vorgaenge.plus_werktage(date(2026, 11, 26), 0) == date(2026, 11, 26)


def test_anlegen_nur_einmal_je_verlauf_und_nur_fuer_die_person(personen):
    chef, mitarbeiter = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    nummer = vorgaenge.lege_an(chef, "f1", "Preisliste", ["tim@unfold.test"], "Tim", JETZT)
    assert vorgaenge.lege_an(chef, "f1", "Preisliste", ["tim@unfold.test"], "Tim", JETZT) is None
    vorgang = vorgaenge.hole(chef, nummer)
    assert (vorgang["status"], vorgang["faellig_am"], vorgang["versuche"], vorgang["hoechstens"]) == ("wartet", date(2026, 12, 1), 0, 2)
    assert vorgang["verlauf"] == [{"am": "2026-11-26", "text": "Mail gesendet"}]
    assert vorgaenge.hole(mitarbeiter, nummer) is None and vorgaenge.liste(mitarbeiter) == []
    assert vorgaenge.lege_an(chef, "", "Neu", ["a@b.de"], "A", JETZT) and vorgaenge.lege_an(chef, "", "Neu", ["a@b.de"], "A", JETZT)  # ohne Verlauf keine Sperre


def test_setzen_verlauf_und_liste(personen):
    chef = personen["nord_inhaber"]
    nummer = vorgaenge.lege_an(chef, "f1", "Preisliste", ["tim@unfold.test"], "Tim", JETZT)
    vorgaenge.setze(chef, nummer, "Antwort von Tim", status="erledigt", abgeschlossen_am=datetime.now(UTC), unbekannt="x")
    vorgang = vorgaenge.hole(chef, nummer)
    assert vorgang["status"] == "erledigt" and vorgang["verlauf"][-1]["text"] == "Antwort von Tim"
    assert vorgaenge.laufende(chef) == [] and [v["id"] for v in vorgaenge.liste(chef)] == [nummer]
    vorgaenge.setze(chef, nummer)                                                      # nichts zu tun
    vorgaenge.setze(chef, nummer, abgeschlossen_am=datetime.now(UTC) - timedelta(days=10))
    assert vorgaenge.liste(chef) == []


def test_antwort_eigene_mail_und_verlauf_finden(personen):
    chef = personen["nord_inhaber"]
    ablage.speichere_mails(chef, [
        mail("s1", "gesendet", faden="f1", vor_tagen=5, betreff="Preisliste", an=["tim@unfold.test"]),
        mail("s2", "gesendet", faden="f1", vor_tagen=2, betreff="AW: Preisliste", an=["tim@unfold.test"]),
        mail("e1", faden="f1", vor_tagen=1, von_name="Tim"),
    ])
    seit = datetime.now(UTC) - timedelta(days=3)
    assert vorgaenge.antwort_seit(chef, "f1", seit)["von_name"] == "Tim"
    assert vorgaenge.antwort_seit(chef, "f1", datetime.now(UTC)) is None and vorgaenge.antwort_seit(chef, "", seit) is None
    letzte = vorgaenge.letzte_eigene(chef, "f1")
    assert letzte["zeit"] > datetime.now(UTC) - timedelta(days=3)                      # die jüngere der beiden
    assert vorgaenge.letzte_eigene(chef, "") is None
    assert vorgaenge.finde_faden(chef, "Preisliste", ["tim@unfold.test", "x@y.de"], datetime.now(UTC) - timedelta(days=6)) == "f1"
    assert vorgaenge.finde_faden(chef, "Preisliste", ["fremd@x.de"], datetime.now(UTC) - timedelta(days=6)) == ""
    assert vorgaenge.finde_faden(chef, "Preisliste", ["tim@unfold.test"], datetime.now(UTC)) == ""
