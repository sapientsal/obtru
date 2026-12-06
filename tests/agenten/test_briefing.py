from datetime import datetime, timedelta

from server.agenten import ablage, briefing
from server.kern.tuer import firmen_verbindung


def test_ueber_nacht_und_fehler(personen):
    chef = personen["nord_inhaber"]
    assert briefing.briefing(chef) is None
    ablage.beende(chef, ablage.beginne(chef, "post", "Listen holen"), "2 neue Listen geholt.")
    ablage.beende(chef, ablage.beginne(chef, "post", "Mails senden"), fehler="Postausgang nicht erreichbar")
    alt = ablage.beginne(chef, "browser", "HubSpot lesen")
    ablage.beende(chef, alt, "101 Händler gelesen")
    with firmen_verbindung(chef["firma_id"]) as verbindung:
        verbindung.execute("UPDATE agent_laeufe SET beendet_am = now() - interval '3 days' WHERE id = %s", (alt,))
    teil = briefing.briefing(chef)
    assert teil.zeilen == ["Über Nacht: Post-Agent – 2 neue Listen geholt.", "Post-Agent hatte einen Fehler: Postausgang nicht erreichbar."]
    assert [e["aufgabe"] for e in teil.daten["erledigt"]] == ["Listen holen"]


def test_ueber_nacht_heisst_seit_gestern_18_uhr():
    jetzt = datetime(2026, 11, 29, 7, 30)
    assert briefing.seit(jetzt) == datetime(2026, 11, 28, 18, 0) == jetzt - timedelta(hours=13, minutes=30)
