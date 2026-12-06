import pytest

from server.kontakte import ablage


def test_namen_vergleichen_und_finden(personen):
    chef = personen["nord_inhaber"]
    assert ablage.schluessel("Autohaus König GmbH & Co. KG") == "könig"
    koenig = ablage.lege_karte_an(chef, "Autohaus König GmbH", "firma", "Händler", emails=["Einkauf@Koenig.test"])
    ablage.lege_karte_an(chef, "Tim Becker", "person", "Kunde", "Unfold")
    assert ablage.finde(chef, "König")["id"] == koenig["id"] and ablage.finde(chef, "autohaus könig")["id"] == koenig["id"]
    assert ablage.finde(chef, email="einkauf@koenig.test")["id"] == koenig["id"]
    assert ablage.finde(chef, "Tim")["name"] == "Tim Becker" and ablage.finde(chef, "Petra") is None
    ablage.lege_karte_an(chef, "Tim Wagner")
    assert ablage.finde(chef, "Tim") is None                                       # nicht eindeutig: lieber nichts
    assert [k["name"] for k in ablage.karten(chef, "becker")] == ["Tim Becker"]
    assert ablage.karten(personen["nord_mitarbeiter"]) == []
    with pytest.raises(ValueError):
        ablage.lege_karte_an(chef, "  ")


def test_gleicher_name_ergaenzt_statt_doppelt(personen):
    chef = personen["nord_inhaber"]
    ablage.lege_karte_an(chef, "König", "firma", emails=["a@k.test"])
    karte = ablage.lege_karte_an(chef, "König", "firma", "Händler", kurz="Opel-Händler", emails=["b@k.test"])
    assert (karte["rolle"], karte["kurz"], sorted(karte["emails"])) == ("Händler", "Opel-Händler", ["a@k.test", "b@k.test"])
    assert len(ablage.karten(chef)) == 1


def test_fakten_mit_zeit_vorschlag_und_vergessen(personen):
    chef = personen["nord_inhaber"]
    karte = ablage.lege_karte_an(chef, "König", "firma")
    eins = ablage.lege_fakt_an(chef, karte["id"], "vorliebe", "Will per Du angeschrieben werden.", "Gespräch vom 01.11.2026")
    assert ablage.lege_fakt_an(chef, karte["id"], "vorliebe", "will per du angeschrieben werden.") is None      # schon da
    assert ablage.lege_fakt_an(chef, karte["id"], "unsinn", "x") is None
    assert ablage.aendere_fakt(chef, eins, "Will per Sie angeschrieben werden.", "Gespräch vom 30.11.2026")
    jetzt = ablage.fakten(chef, karte["id"])
    assert [f["text"] for f in jetzt] == ["Will per Sie angeschrieben werden."]
    assert [f["text"] for f in ablage.fakten(chef, karte["id"], frueher=True)] == ["Will per Du angeschrieben werden."]
    vorschlag = ablage.lege_fakt_an(chef, karte["id"], "offen", "Wartet auf die Lieferzeit.", "Mail vom 27.11.2026", vorschlag=True)
    assert next(f for f in ablage.fakten(chef, karte["id"]) if f["id"] == vorschlag)["status"] == "vorschlag"
    assert ablage.karten(chef)[0]["vorschlaege"] == 1
    assert ablage.bestaetige_vorschlag(chef, vorschlag) and not ablage.bestaetige_vorschlag(chef, vorschlag)
    assert ablage.beende_fakt(chef, vorschlag) and not ablage.beende_fakt(chef, vorschlag)
    assert ablage.vergiss_fakt(chef, jetzt[0]["id"])
    assert [f["text"] for f in ablage.fakten(chef, karte["id"], frueher=True)] == ["Wartet auf die Lieferzeit."]
    assert not ablage.vergiss_fakt(personen["nord_mitarbeiter"], vorschlag)
    assert ablage.vergiss_karte(chef, karte["id"]) and ablage.karten(chef) == []
