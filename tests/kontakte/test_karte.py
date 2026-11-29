from server.kontakte import ablage, karte, quellen


def test_karte_als_text_ohne_vorschlaege_mit_bereichen(personen):
    chef = personen["nord_inhaber"]
    k = ablage.lege_karte_an(chef, "Autohaus König", "firma", "Händler", kurz="Opel-Händler in Köln")
    ablage.lege_fakt_an(chef, k["id"], "vorliebe", "Will per Sie angeschrieben werden.", "Gespräch vom 28.11.2026")
    ablage.lege_fakt_an(chef, k["id"], "offen", "Wartet auf die Lieferzeit.", "Mail vom 27.11.2026", vorschlag=True)
    quellen.registriere("Händler-Angebote", lambda konto, name: ["Sucht Opel, Mercedes."])
    text = karte.fuer(chef, "König")
    assert text.startswith("Autohaus König · Händler — Opel-Händler in Köln")
    assert "- Mag und mag nicht: Will per Sie angeschrieben werden. (seit " in text and "Gespräch vom 28.11.2026)" in text
    assert "Lieferzeit" not in text                                                  # ein Vorschlag gilt noch nicht
    assert text.endswith("- Händler-Angebote: Sucht Opel, Mercedes.")
    assert "Händler-Angebote" not in karte.fuer(chef, "König", mit_bereichen=False)
    assert karte.fuer(chef, "Unbekannt") == "- Händler-Angebote: Sucht Opel, Mercedes."   # nur der Bereich kennt ihn
    assert karte.fuer(chef, "Unbekannt", mit_bereichen=False) == ""
