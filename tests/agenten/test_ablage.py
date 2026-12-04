from server.agenten import ablage
from server.kern.tuer import firmen_verbindung


def test_beginnen_schritte_beenden_und_nur_eigene(personen):
    chef, kollege = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    nummer = ablage.beginne(chef, "browser", "Händler aus HubSpot lesen")
    ablage.schritt(chef, nummer, "Öffne Zeile 3 von 101", 3, 101)
    lauf = ablage.laeufe(chef)[0]
    assert (lauf["status"], lauf["schritt"], lauf["fortschritt"], lauf["gesamt"]) == ("laeuft", "Öffne Zeile 3 von 101", 3, 101)
    assert ablage.laeufe(kollege) == []
    ablage.beende(chef, nummer, "101 Händler gelesen")
    lauf = ablage.laeufe(chef)[0]
    assert (lauf["status"], lauf["ergebnis"], lauf["schritt"]) == ("fertig", "101 Händler gelesen", "") and lauf["beendet_am"]


def test_fehler_vergessen_und_aufraeumen(personen):
    chef = personen["nord_inhaber"]
    leer = ablage.beginne(chef, "post", "Listen aus Gmail holen")
    ablage.beende(chef, leer, "Keine neuen Listen", vergessen=True)
    assert ablage.laeufe(chef) == []                                       # nichts bewirkt: bleibt nicht stehen
    kaputt = ablage.beginne(chef, "post", "Mails senden")
    ablage.beende(chef, kaputt, fehler="Gmail nicht erreichbar", vergessen=True)
    assert ablage.laeufe(chef)[0]["status"] == "fehler"                    # Fehler bleiben immer sichtbar
    alt = ablage.beginne(chef, "schreib", "Mails schreiben")
    haengt = ablage.beginne(chef, "browser", "HubSpot kennenlernen")
    with firmen_verbindung(chef["firma_id"]) as verbindung:
        verbindung.execute("UPDATE agent_laeufe SET begonnen_am = now() - interval '40 days' WHERE id = %s", (alt,))
        verbindung.execute("UPDATE agent_laeufe SET geaendert_am = now() - interval '2 hours' WHERE id = %s", (haengt,))
    laeufe = {l["id"]: l for l in ablage.laeufe(chef)}
    assert alt not in laeufe and laeufe[haengt]["status"] == "fehler" and "Unterbrochen" in laeufe[haengt]["fehler"]


def test_plaene_speichern(personen):
    chef = personen["nord_inhaber"]
    nummer = ablage.lege_plan_an(chef, "Hol die Listen", [{"art": "listen_holen", "titel": "Listen holen", "status": "offen"}])
    assert ablage.plaene(chef)[0]["status"] == "laeuft"
    ablage.setze_plan(chef, nummer, [{"art": "listen_holen", "titel": "Listen holen", "status": "fertig", "ergebnis": "2 neue"}], "fertig")
    stand = ablage.plaene(chef)[0]
    assert stand["status"] == "fertig" and stand["beendet_am"] and stand["schritte"][0]["ergebnis"] == "2 neue"
    assert ablage.plaene(personen["nord_mitarbeiter"]) == []


def test_heute_zaehlt_fertige_und_fehler_je_agent(personen):
    chef = personen["nord_inhaber"]
    for ergebnis, fehler in [("2 Listen", ""), ("1 Liste", ""), ("", "Gmail weg")]:
        ablage.beende(chef, ablage.beginne(chef, "post", "Listen holen"), ergebnis, fehler)
    gestern = ablage.beginne(chef, "browser", "HubSpot lesen")
    ablage.beende(chef, gestern, "fertig")
    with firmen_verbindung(chef["firma_id"]) as verbindung:
        verbindung.execute("UPDATE agent_laeufe SET beendet_am = now() - interval '2 days' WHERE id = %s", (gestern,))
    ablage.beginne(chef, "schreib", "Mails schreiben")                      # läuft noch: zählt nicht
    assert ablage.heute(chef) == {"post": {"fertig": 2, "fehler": 1}}
    assert ablage.heute(personen["nord_mitarbeiter"]) == {}
