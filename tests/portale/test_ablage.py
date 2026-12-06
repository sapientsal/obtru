from server.portale import ablage


def test_anfragen_je_person(personen):
    chef, mitarbeiter = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    nummer = ablage.lege_anfrage_an(chef, "crm", " Wie viele Verträge gestern? ")
    ablage.melde_schritt(chef, nummer, "Lese „Statistik“ …")
    assert [(a["frage"], a["status"], a["schritt"]) for a in ablage.anfragen(chef)] == [("Wie viele Verträge gestern?", "laeuft", "Lese „Statistik“ …")]
    assert ablage.anfragen(mitarbeiter) == []
    ablage.melde_schritt(mitarbeiter, nummer, "fremd")
    ablage.schliesse_anfrage(chef, nummer, antwort="12 Verträge.", quelle="https://crm/statistik")
    anfrage = ablage.anfragen(chef)[0]
    assert (anfrage["status"], anfrage["antwort"], anfrage["schritt"], anfrage["fertig_am"] is not None) == ("fertig", "12 Verträge.", "", True)
    fehler = ablage.lege_anfrage_an(chef, "crm", "x")
    ablage.schliesse_anfrage(chef, fehler, fehler="Nicht gefunden")
    assert ablage.anfragen(chef)[0]["status"] == "fehler"
    ablage.haenge_ab(chef)


def test_karte_merkt_sich_seiten_und_veraenderungen(personen):
    chef, mitarbeiter = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    abdruck = ablage.fingerabdruck(["Übersicht", "Statistik"])
    assert abdruck == ablage.fingerabdruck(["Übersicht", "Statistik"]) != ablage.fingerabdruck(["Übersicht", "Auswertungen"])
    assert not ablage.merke_seite(chef, "crm", "https://crm/statistik", "Statistik", "Verträge pro Tag", abdruck)
    assert not ablage.merke_seite(chef, "crm", "https://crm/statistik", "Statistik", "", abdruck)          # leerer Inhalt überschreibt nicht
    assert ablage.karte(chef, "crm") == [{"adresse": "https://crm/statistik", "titel": "Statistik", "inhalt": "Verträge pro Tag", "weg": [],
                                          "wichtig": False}]
    assert ablage.karte(chef, "crm", nur_wichtige=True) == []
    ablage.merke_seite(chef, "crm", "https://crm/start#obtru:Gebiete", "Gebiete", "Freie Gebiete", abdruck, ["Gebiete"], True)
    ablage.merke_seite(chef, "crm", "https://crm/start#obtru:Gebiete", "Gebiete", "", abdruck)                 # ohne weg: bleibt
    assert ablage.karte(chef, "crm", nur_wichtige=True) == [{"adresse": "https://crm/start#obtru:Gebiete", "titel": "Gebiete",
                                                             "inhalt": "Freie Gebiete", "weg": ["Gebiete"], "wichtig": True}]
    ablage.vergiss_seite(chef, "crm", "https://crm/start#obtru:Gebiete")
    assert ablage.merke_seite(chef, "crm", "https://crm/statistik", "Statistik", "Verträge pro Tag", ablage.fingerabdruck(["Neu"]))
    assert ablage.karte(mitarbeiter, "crm") == [] and ablage.karte(chef, "accountable") == []
    ablage.merke_seite(chef, "crm", "https://crm/start", "Start", "", abdruck)
    assert len(ablage.karte(chef, "crm")) == 1                                                                 # nur Seiten mit Inhalt
    ablage.vergiss_seite(chef, "crm", "https://crm/statistik")
    assert ablage.karte(chef, "crm") == []
    for nr in range(ablage.SEITEN_HOECHSTENS + 5):
        ablage.merke_seite(chef, "crm", f"https://crm/{nr}", "x", "y", abdruck)
    assert len(ablage.karte(chef, "crm")) == ablage.SEITEN_HOECHSTENS
    ablage.lege_anfrage_an(chef, "crm", "x")
    ablage.vergiss_alles(chef, "crm")
    assert ablage.karte(chef, "crm") == [] and ablage.anfragen(chef) == []
