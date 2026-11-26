from datetime import timedelta

from server.post import ablage, ueberblick
from tests.post.hilfe import mail, termin


def test_ueberblick_und_text_fuer_das_gespraech(personen):
    chef, tag = personen["nord_inhaber"], ueberblick.heute()
    assert ueberblick.fuer(chef) == {"termine": [], "mails_warten_auf_antwort": [], "du_wartest_auf_antwort": [], "im_blick": []}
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
