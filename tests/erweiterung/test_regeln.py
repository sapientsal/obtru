from server.erweiterung import regeln


def test_heikel_erkennt_was_nach_aussen_geht():
    for wort in ("Jetzt kaufen", "Zahlungspflichtig bestellen", "Nachricht senden", "Absenden", "Konto löschen", "Veröffentlichen", "Buchung abschließen",
                 "Submit", "Pay now", "Anfrage stellen", "Speichern", "Abmelden"):
        assert regeln.heikel(wort), wort
    for wort in ("Suchen", "Weiter", "Filter anwenden", "Mehr anzeigen", "Nächste Seite"):
        assert not regeln.heikel(wort), wort


def test_wann_ein_ja_noetig_ist():
    link, knopf = {"art": "link", "text": "911"}, {"art": "knopf", "text": "Mehr anzeigen"}
    suchen, kaufen = {"art": "aktion", "text": "Suchen"}, {"art": "aktion", "text": "Jetzt kaufen"}
    ort, text = {"art": "feld", "text": "Wohin?", "suche": True}, {"art": "feld", "text": "Deine Mitteilung", "suche": False}
    for modus in regeln.MODI:
        assert not regeln.braucht_ja({"art": "gehe"}, link, modus) and not regeln.braucht_ja({"art": "klicke"}, knopf, modus)
        assert not regeln.braucht_ja({"art": "blaettere"}, None, modus) and not regeln.braucht_ja({"art": "tippe", "absenden": False}, text, modus)
        assert regeln.braucht_ja({"art": "klicke"}, kaufen, modus)                                   # Heikles immer
        assert regeln.braucht_ja({"art": "tippe", "absenden": True}, text, modus)                    # abschicken aus einem Feld, das keine Suche ist
    assert regeln.braucht_ja({"art": "klicke"}, suchen, "fragen") and not regeln.braucht_ja({"art": "klicke"}, suchen, "allein")
    for modus in regeln.MODI:                                                                        # eine Suche abschicken ist Ansehen
        assert not regeln.braucht_ja({"art": "tippe", "absenden": True}, ort, modus)
        assert not regeln.braucht_ja({"art": "klicke"}, {"art": "aktion", "text": "In E-Mails suchen", "sendet": True, "suche": True}, modus)
        assert regeln.braucht_ja({"art": "klicke"}, {"art": "aktion", "text": "Nachricht senden", "sendet": True, "suche": True}, modus)
        assert regeln.braucht_ja({"art": "tippe", "absenden": True}, {"art": "feld", "text": "Nachricht suchen und senden", "suche": True}, modus)


def test_frage_zum_ja_nennt_was_ausgefuellt_ist():
    satz = regeln.frage_zum_ja({"art": "klicke"}, {"art": "aktion", "text": "Suchen"}, {"Wohin?": "Hamburg", "Anreise": "12.12."})
    assert satz == "Soll ich auf „Suchen“ klicken? Ausgefüllt habe ich: Wohin?: Hamburg; Anreise: 12.12.."
    assert regeln.frage_zum_ja({"art": "tippe", "wert": "Hamburg"}, {"art": "feld", "text": "Wohin?"}, {}) == "Soll ich „Hamburg“ in „Wohin?“ eintragen und abschicken?"


def test_zu_einer_zweiten_website_nur_wenn_die_person_sie_nennt():
    gesagt = "Nimm die Zahlen aus HubSpot und trag sie bei LinkedIn ein, Adresse app.hubspot.com."
    assert regeln.darf_oeffnen("linkedin.com", gesagt) and regeln.darf_oeffnen("de.linkedin.com", gesagt) and regeln.darf_oeffnen("app.hubspot.com", gesagt)
    assert not regeln.darf_oeffnen("boese-seite.com", gesagt) and not regeln.darf_oeffnen("in.com", gesagt)        # „in“ steckt in „LinkedIn“, zählt aber nicht
    assert not regeln.darf_oeffnen("linked.com", gesagt) and not regeln.darf_oeffnen("localhost", gesagt)


def test_direkt_springen_nur_auf_seiten_die_obtru_schon_kennt():
    kennt = [{"titel": "Buchungen", "adresse": "https://secure.booking.com/mytrips.de.html"}]
    assert regeln.darf_springen("https://secure.booking.com/mytrips.de.html", kennt) and regeln.darf_springen("https://secure.booking.com/mytrips.de.html/", kennt)
    assert not regeln.darf_springen("https://secure.booking.com/konto-loeschen", kennt) and not regeln.darf_springen("https://boese.com/", [])


def test_ansehen_braucht_kein_ja_abschicken_schon():
    """Aus dem Booking-Gespräch vom 03.12.2026: Obtru fragte dreimal um Erlaubnis, nur um eine Buchung zu öffnen."""
    klick = {"art": "klicke"}
    karte = {"art": "aktion", "text": "Das Familienreich, 9. bis 13. November, abgeschlossen", "sendet": False}
    assert not regeln.braucht_ja(klick, karte, "fragen") and not regeln.braucht_ja(klick, {"art": "aktion", "text": "Zahlungsbeleg drucken", "sendet": False}, "fragen")
    assert regeln.braucht_ja(klick, {"art": "aktion", "text": "Rechnung anfordern", "sendet": False}, "fragen")            # klingt heikel
    assert regeln.braucht_ja(klick, {"art": "aktion", "text": "Weiter", "sendet": True}, "fragen")                         # sitzt in einem Formular
    assert regeln.braucht_ja(klick, {"art": "aktion", "text": "Weiter"}, "fragen")                                         # ältere Erweiterung: gilt als sendend
    assert not regeln.braucht_ja(klick, {"art": "aktion", "text": "Weiter", "sendet": True}, "allein")
    assert regeln.braucht_ja(klick, {"art": "aktion", "text": "Jetzt kaufen", "sendet": False}, "allein")
