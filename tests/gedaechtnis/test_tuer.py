from server.gedaechtnis import ablage, tuer


def test_tuer_stellt_das_noetige_bereit():
    assert all(hasattr(tuer, name) for name in tuer.__all__)


def test_kennenlern_auftrag_kennt_den_stand(personen):
    wer = personen["nord_inhaber"]
    assert "- Wer du bist" in tuer.kennenlern_auftrag(wer)
    ablage.lege_an(wer, "ich", "person", "Du führst eine Vertriebsagentur.", "kennenlernen")
    assert "- Wer du bist" not in tuer.kennenlern_auftrag(wer)


def test_firmenwissen_aus_meeting_gilt_nur_bei_der_leitung_sofort(personen):
    chef, mitarbeiter = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    assert tuer.halte_fuer_firma_fest(chef, "entscheidung", "Erst die Daten.", "meeting", True)
    assert tuer.halte_fuer_firma_fest(chef, "regel", "Paten für neue Partner.", "meeting", False)
    assert tuer.halte_fuer_firma_fest(mitarbeiter, "entscheidung", "Vom Mitarbeiter.", "meeting", True)
    stand = ablage.liste(chef)
    assert [e["text"] for e in stand["firma"]] == ["Erst die Daten."]
    assert [e["text"] for e in stand["vorschlaege"]] == ["Paten für neue Partner.", "Vom Mitarbeiter."]


def test_wartet_text_nur_fuer_die_leitung(personen):
    chef, mitarbeiter = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    ablage.lege_an(mitarbeiter, "firma", "regel", "Neue Partner bekommen einen Paten.", "gesagt")
    assert tuer.wartet_text(chef) == "- Vorschlag für die Firma: Neue Partner bekommen einen Paten."
    assert tuer.wartet_text(mitarbeiter) == ""


def test_ueberblick_fuer_das_mitdenken(personen):
    chef, mitarbeiter = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    ablage.lege_an(chef, "ich", "vorhaben", "Du führst gerade das CRM ein.", "gesagt")
    ablage.lege_an(mitarbeiter, "firma", "regel", "Neue Partner bekommen einen Paten.", "gesagt")
    blick = tuer.ueberblick(chef)
    assert [(e["art"], e["nur_vorschlag"]) for e in blick] == [("vorhaben", False), ("regel", True)] and len(blick[0]["seit"]) == 10
    assert tuer.ueberblick(personen["sued_inhaber"]) == []                 # andere Firma sieht nichts
    assert tuer.ueberblick(personen["nord_mitarbeiter"]) == []             # Vorschläge sind nur für die Leitung Stoff
