from server.erweiterung import orte


def test_websites_der_person_merken_und_wiederfinden(personen):
    chef = personen["nord_inhaber"]
    assert orte.liste(chef) == [] and orte.als_text([]) == ""
    orte.merke(chef, "crm.unfoldsales.de", "  Unfold Sales   CRM ")
    orte.merke(chef, "CRM.unfoldsales.de")                              # ohne Titel: der alte bleibt
    orte.merke(chef, "booking.com", "Booking.com")
    orte.merke(chef, "x")                                               # zu kurz: nichts
    liste = orte.liste(chef)
    assert [(o["bereich"], o["titel"], o["anzahl"]) for o in liste] == [("booking.com", "Booking.com", 1), ("crm.unfoldsales.de", "Unfold Sales CRM", 2)]
    assert orte.liste(personen["nord_mitarbeiter"]) == [] and orte.liste(personen["sued_inhaber"]) == []
    assert orte.finde(liste, "das CRM") == "crm.unfoldsales.de" and orte.finde(liste, "Booking") == "booking.com" and orte.finde(liste, "unfoldsales") == "crm.unfoldsales.de"
    assert orte.finde(liste, "LinkedIn") is None and orte.finde(liste, "die Seite") is None
    assert orte.namen(liste) == ["Booking.com", "booking.com", "Unfold Sales CRM", "crm.unfoldsales.de"]
    assert "crm.unfoldsales.de („Unfold Sales CRM“)" in orte.als_text(liste) and "frag nicht noch einmal" in orte.als_text(liste)
    doppelt = [*liste, {"bereich": "crm.andere.de", "titel": "Anderes CRM", "anzahl": 1}]
    assert orte.finde(doppelt, "das CRM") is None                        # zwei passen: lieber nachfragen
