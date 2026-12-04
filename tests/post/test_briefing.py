from datetime import timedelta

from server.post import ablage, briefing, entwuerfe, ueberblick
from tests.post.hilfe import mail, termin


def test_termine_entwuerfe_und_offene_mails(personen):
    chef, tag = personen["nord_inhaber"], ueberblick.heute()
    assert briefing.briefing(chef) is None
    ablage.ersetze_termine(chef, [termin("t1", f"{tag}T10:00:00", f"{tag}T11:00:00", "Jour fixe"),
                                  termin("t2", f"{tag}T15:00:00", f"{tag}T16:00:00", "Rückruf"),
                                  termin("t3", f"{tag + timedelta(days=2)}T09:00:00", f"{tag + timedelta(days=2)}T10:00:00", "Später")])
    ablage.speichere_mails(chef, [mail("frage", faden="f1", vor_tagen=1, offen=True, zusammenfassung="Fragt nach der Laufzeit.")])
    nummer = entwuerfe.lege_an(chef, "Laufzeit", None, ["brandt@wobcom.test"], "Herr Brandt")
    entwuerfe.ist_fertig(chef, nummer, "AW: Vertrag", "Passt.", [])
    teil = briefing.briefing(chef)
    assert teil.zeilen == ["Heute 2 Termine, der erste um 10:00: Jour fixe.", "Die Antwort an Herr Brandt liegt zum Senden bereit.",
                           "1 Mail wartet auf deine Antwort."]
    assert [t["titel"] for t in teil.daten["termine_heute"]] == ["Jour fixe", "Rückruf"]
    assert briefing.briefing(personen["nord_mitarbeiter"]) is None
