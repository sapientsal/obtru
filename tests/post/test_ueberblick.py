from datetime import timedelta

from server.post import ablage, ueberblick
from tests.post.hilfe import mail, termin


def test_ueberblick_und_text_fuer_das_gespraech(personen):
    chef, tag = personen["nord_inhaber"], ueberblick.heute()
    assert ueberblick.fuer(chef) == {"termine": [], "mails_warten_auf_antwort": [], "neu_im_postfach": [], "du_wartest_auf_antwort": [], "im_blick": []}
    assert ueberblick.als_text(chef) == ""
    morgen = tag + timedelta(days=1)
    ablage.ersetze_termine(chef, [
        termin("t1", f"{tag}T10:00:00", f"{tag}T11:00:00", "Jour fixe", ort="Besprechungsraum"),
        termin("t2", f"{morgen}T00:00:00", f"{morgen + timedelta(days=1)}T00:00:00", "Messe", ganztag=True),
        termin("t3", f"{tag + timedelta(days=5)}T09:00:00", f"{tag + timedelta(days=5)}T10:00:00", "Später"),
    ])
    ablage.speichere_mails(chef, [
        mail("frage", faden="f1", vor_tagen=3, offen=True, zusammenfassung="Fragt, ob die Laufzeit im Vertrag passt."),
        mail("meine", "gesendet", faden="f2", vor_tagen=5, offen=True, an=["tim@unfold.test"], zusammenfassung="Bittet um die Preisliste."),
    ])
    blick = ueberblick.fuer(chef)
    assert [t["titel"] for t in blick["termine"]] == ["Jour fixe", "Messe", "Später"] and blick["termine"][0]["beginn"].endswith("T10:00")
    assert blick["mails_warten_auf_antwort"][0]["von"] == "Herr Brandt" and blick["du_wartest_auf_antwort"][0]["an"] == "tim@unfold.test"
    text = ueberblick.als_text(chef)
    assert "- heute 10:00 bis 11:00 Uhr: Jour fixe (Besprechungsraum)" in text and "- morgen ganztägig: Messe" in text and "Später" not in text
    assert "- von Herr Brandt am " in text and "Fragt, ob die Laufzeit im Vertrag passt." in text
    assert "- an tim@unfold.test seit " in text and ueberblick.als_text(personen["nord_mitarbeiter"]) == ""


def test_neueste_mails_stehen_im_wissen_auch_ohne_offene_antwort(personen):
    chef = personen["nord_inhaber"]
    ablage.speichere_mails(chef, [
        mail("dirk", von_name="Dirk", zusammenfassung="Schickt den Vertragsentwurf.", vor_tagen=0.005),
        mail("werbung", von_name="Newsletter", zusammenfassung="Angebote der Woche.", vor_tagen=0.1, art="rundschreiben"),
        mail("frage", von_name="Frau Sommer", zusammenfassung="Fragt nach dem Termin.", vor_tagen=0.2, offen=True),
        mail("alt", von_name="Alt", vor_tagen=3), mail("meine", "gesendet", vor_tagen=0.01),
    ])
    assert [m["von_name"] for m in ablage.neueste(chef)] == ["Dirk", "Newsletter", "Frau Sommer"] and ablage.neueste(personen["nord_mitarbeiter"]) == []
    text = ueberblick.als_text(chef)
    assert "Neueste Mails im Postfach (letzte 24 Stunden, neueste zuerst):" in text and " von Dirk: Schickt den Vertragsentwurf." in text
    assert "von Newsletter: Angebote der Woche. (Rundschreiben)" in text and "Fragt nach dem Termin. – braucht eine Antwort" in text
    assert "von Alt" not in text
    neu = ueberblick.fuer(chef)["neu_im_postfach"]
    assert [(m["von"], m["art"], m["antwort_offen"]) for m in neu] == [("Dirk", "persoenlich", False), ("Newsletter", "rundschreiben", False), ("Frau Sommer", "persoenlich", True)]
    assert len(neu[0]["um"]) == 5 and neu[0]["worum"] == "Schickt den Vertragsentwurf."


def test_bei_mehreren_postfaechern_steht_dabei_woher_etwas_kommt(personen, monkeypatch):
    """Entscheidung 044: Mit mehr als einem Postfach steht an Mails und Terminen der Name des Postfachs, und ob es privat ist."""
    from tests.post.hilfe import verbinde
    chef, tag = personen["nord_inhaber"], ueberblick.heute()
    firma = verbinde(monkeypatch, chef, bezeichnung="Geschäftlich")
    ablage.speichere_mails(chef, [mail("m1", vor_tagen=0.01, offen=True, von_name="Herr Brandt")], firma["id"])
    assert "[Postfach" not in ueberblick.als_text(chef) and ueberblick.fuer(chef)["neu_im_postfach"][0]["postfach"] == ""   # ein Postfach: kein Zusatz
    privat = verbinde(monkeypatch, chef, email="salem@privat.test", fach="zwei", bezeichnung="Privat", privat=True)
    ablage.speichere_mails(chef, [mail("p1", vor_tagen=0.02, offen=True, von_name="Mama", zusammenfassung="Fragt nach Sonntag.")], privat["id"])
    ablage.ersetze_termine(chef, [termin("t1", f"{tag}T18:00:00", f"{tag}T19:00:00", "Zahnarzt")], privat["id"])
    blick = ueberblick.fuer(chef)
    assert {(m["von"], m["postfach"], m["privat"]) for m in blick["neu_im_postfach"]} == {("Herr Brandt", "Geschäftlich", False), ("Mama", "Privat", True)}
    assert blick["termine"][0]["postfach"] == "Privat" and blick["termine"][0]["privat"] is True
    assert {(m["von"], m["privat"]) for m in blick["mails_warten_auf_antwort"]} == {("Herr Brandt", False), ("Mama", True)}
    text = ueberblick.als_text(chef)
    assert "Fragt nach Sonntag. – braucht eine Antwort [Postfach Privat, privat]" in text and "[Postfach Geschäftlich]" in text
    assert "Zahnarzt [Postfach Privat, privat]" in text


def test_obtru_kennt_im_gespraech_den_text_seiner_entwuerfe():
    from datetime import UTC, datetime
    from server.post import ueberblick
    grund = {"an": ["tim@unfold.test"], "an_name": "Tim", "betreff": "Zahlen", "anlass": "Zahlen vom November", "senden_am": None}
    text = ueberblick.entwuerfe_text([
        {**grund, "status": "offen", "text": "Hallo Tim,\n\nschickst du mir die Zahlen?\n\nSalem"},
        {**grund, "status": "offen", "text": "Kurz", "an": [], "an_name": "", "senden_am": datetime(2026, 12, 7, 7, 0, tzinfo=UTC)},
        {**grund, "status": "wird_geschrieben", "text": ""}])
    assert "Text: Hallo Tim, schickst du mir die Zahlen? Salem" in text and "wartet auf das Ja" in text
    assert "geht am 07.12. um 08:00 Uhr von selbst hinaus" in text and "Die Adresse fehlt noch." in text
    assert "wird gerade geschrieben. Anlass: Zahlen vom November" in text
