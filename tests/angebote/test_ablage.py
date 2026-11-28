from server.angebote import ablage


def test_listen_je_person_und_einstellungen(personen):
    chef, mitarbeiter = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    nummer = ablage.speichere(chef, "KW45.xlsx", "application/x", b"PK", "gmail", [{"modell": "A 250 e", "stueck": 1}], {"stueck": 1},
                              mail_kennung="<m1>", mail_betreff="Liste KW45")
    assert ablage.speichere(chef, "KW45.xlsx", "application/x", b"PK", "gmail", [], {}, mail_kennung="<m1>") is None     # doppelt
    assert ablage.schon_da(chef, "<m1>", "KW45.xlsx") and not ablage.schon_da(chef, "<m2>", "KW45.xlsx")
    liste = ablage.liste(chef)
    assert [(l["name"], l["groesse"], l["mail_betreff"], l["zusammenfassung"]) for l in liste] == [("KW45.xlsx", 2, "Liste KW45", {"stueck": 1})]
    assert ablage.liste(mitarbeiter) == [] and ablage.hole(mitarbeiter, nummer) is None
    assert bytes(ablage.hole(chef, nummer)["daten"]) == b"PK" and ablage.hole(chef, nummer)["fahrzeuge"][0]["modell"] == "A 250 e"
    assert ablage.einstellungen(chef) == {"listen_von": "", "zuletzt_abgerufen_am": None}
    ablage.setze_einstellungen(chef, "lieferant.test")
    ablage.setze_einstellungen(chef, None, abgerufen=True)
    stand = ablage.einstellungen(chef)
    assert stand["listen_von"] == "lieferant.test" and stand["zuletzt_abgerufen_am"] is not None
    assert ablage.einstellungen(mitarbeiter)["listen_von"] == ""
    assert not ablage.loesche(mitarbeiter, nummer) and ablage.loesche(chef, nummer) and ablage.liste(chef) == []
