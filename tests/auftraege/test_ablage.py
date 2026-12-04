from datetime import date

from server.auftraege import ablage
from server.kern import datenbank

TAG = date(2026, 11, 26)


def test_ein_lauf_je_person_art_und_tag(personen):
    chef, mitarbeiter = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    assert ablage.stand(chef, "aufgefallen", TAG) is None
    assert ablage.beginne(chef, "aufgefallen", TAG) and ablage.stand(chef, "aufgefallen", TAG) == "laeuft"
    assert not ablage.beginne(chef, "aufgefallen", TAG)                 # läuft schon
    ablage.beende(chef, "aufgefallen", TAG)
    assert ablage.stand(chef, "aufgefallen", TAG) == "fertig" and not ablage.beginne(chef, "aufgefallen", TAG)
    assert ablage.beginne(mitarbeiter, "aufgefallen", TAG)              # andere Person
    assert ablage.beginne(chef, "aufgefallen", date(2026, 11, 27))      # anderer Tag
    assert ablage.beginne(chef, "briefing", TAG)                        # andere Art
    ablage.beende(chef, "briefing", TAG, "Arbeitskopf nicht erreichbar")
    assert ablage.stand(chef, "briefing", TAG) == "fehler"
    assert ablage.stand(personen["sued_inhaber"], "aufgefallen", TAG) is None


def test_haengender_lauf_darf_noch_einmal_beginnen(personen):
    chef = personen["nord_inhaber"]
    assert ablage.beginne(chef, "aufgefallen", TAG)
    with datenbank.system_verbindung() as verbindung:
        verbindung.execute("UPDATE auftragslaeufe SET begonnen_am = now() - interval '2 hours'")
    assert ablage.beginne(chef, "aufgefallen", TAG) and not ablage.beginne(chef, "aufgefallen", TAG)
