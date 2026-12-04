import uuid

import pytest

from server.gedaechtnis import ablage


def test_persoenliches_gilt_sofort_und_ist_nur_fuer_die_person_sichtbar(personen):
    wer = personen["nord_mitarbeiter"]
    nummer = ablage.lege_an(wer, "ich", "stil", " Schreibt kurz und per Du. ", "kennenlernen")
    eintrag = ablage.liste(wer)["ich"][0]
    assert (eintrag["id"], eintrag["text"], eintrag["status"], eintrag["herkunft"]) == (
        nummer, "Schreibt kurz und per Du.", "gilt", "kennenlernen")
    assert ablage.liste(personen["nord_inhaber"])["ich"] == []      # auch der Chef sieht es nicht
    assert ablage.liste(personen["sued_inhaber"]) == {"ich": [], "firma": [], "vorschlaege": []}


def test_firmenwissen_ist_zuerst_ein_vorschlag(personen):
    mitarbeiter, kollege, chef = personen["nord_mitarbeiter"], None, personen["nord_inhaber"]
    nummer = ablage.lege_an(mitarbeiter, "firma", "regel", "Rabatte über 10 % gibt nur der Chef frei.", "nebenbei")
    assert ablage.liste(mitarbeiter)["firma"] == []
    assert [e["id"] for e in ablage.liste(mitarbeiter)["vorschlaege"]] == [nummer]      # wer vorschlägt, sieht es
    vorschlag = ablage.liste(chef)["vorschlaege"][0]
    assert vorschlag["von_name"] == "mitarbeiter nord"
    assert ablage.entscheide(mitarbeiter, nummer, True) is None                          # nur die Leitung entscheidet
    assert ablage.entscheide(chef, nummer, True)["text"].startswith("Rabatte")
    assert [e["text"] for e in ablage.liste(mitarbeiter)["firma"]] == ["Rabatte über 10 % gibt nur der Chef frei."]
    assert ablage.liste(chef)["vorschlaege"] == []
    assert ablage.entscheide(chef, nummer, True) is None                                 # nur einmal
    assert ablage.liste(personen["sued_inhaber"])["firma"] == []                         # andere Firma sieht nichts


def test_auch_der_inhaber_bestaetigt_firmenwissen_selbst(personen):
    chef = personen["nord_inhaber"]
    nummer = ablage.lege_an(chef, "firma", "entscheidung", "Erst die Datenübernahme, dann neue Funktionen.", "nebenbei")
    assert ablage.liste(chef)["firma"] == [] and len(ablage.liste(chef)["vorschlaege"]) == 1
    ablage.entscheide(chef, nummer, False)
    assert ablage.liste(chef) == {"ich": [], "firma": [], "vorschlaege": []}


def test_aendern_und_loeschen_nur_mit_recht(personen):
    mitarbeiter, chef, fremd = personen["nord_mitarbeiter"], personen["nord_inhaber"], personen["sued_inhaber"]
    mein = ablage.lege_an(mitarbeiter, "ich", "ziele", "Teamleiter werden.", "gesagt")
    regel = ablage.lege_an(chef, "firma", "regel", "Alte Regel.", "gesagt")
    ablage.entscheide(chef, regel, True)
    assert not ablage.aendere(chef, mein, "Gekapert") and not ablage.loesche(fremd, mein)
    assert ablage.aendere(mitarbeiter, mein, "Bis Sommer Teamleiter werden.")
    assert not ablage.aendere(mitarbeiter, regel, "Meine Regel") and not ablage.loesche(mitarbeiter, regel)
    assert ablage.aendere(chef, regel, "Neue Regel.") and not ablage.aendere(fremd, regel, "x")
    assert ablage.liste(mitarbeiter)["ich"][0]["text"] == "Bis Sommer Teamleiter werden."
    assert ablage.liste(mitarbeiter)["firma"][0]["text"] == "Neue Regel."
    assert ablage.loesche(mitarbeiter, mein) and ablage.loesche(chef, regel)
    assert not ablage.loesche(mitarbeiter, uuid.uuid4())


def test_falsche_eingaben_werden_abgelehnt(personen):
    wer = personen["nord_inhaber"]
    for werte in (("ich", "regel", "x", "gesagt"), ("ich", "stil", "x", "erfunden"), ("ich", "stil", "  ", "gesagt"),
                  ("ich", "stil", "x" * 601, "gesagt")):
        with pytest.raises(ValueError):
            ablage.lege_an(wer, *werte)
    nummer = ablage.lege_an(wer, "ich", "stil", "x", "gesagt")
    with pytest.raises(ValueError):
        ablage.aendere(wer, nummer, "")


def test_obergrenze_je_person(personen, monkeypatch):
    monkeypatch.setattr(ablage, "MAX_EINTRAEGE_JE_PERSON", 2)
    wer = personen["nord_inhaber"]
    assert ablage.lege_an(wer, "ich", "stil", "a", "gesagt") and ablage.lege_an(wer, "ich", "stil", "b", "gesagt")
    assert ablage.lege_an(wer, "ich", "stil", "c", "gesagt") is None


def test_text_fuer_das_gespraech_enthaelt_eigenes_und_geltende_regeln(personen):
    mitarbeiter, chef = personen["nord_mitarbeiter"], personen["nord_inhaber"]
    ablage.lege_an(mitarbeiter, "ich", "stil", "Schreibt per Du.", "gesagt")
    ablage.lege_an(chef, "ich", "ziele", "Geheimes Ziel des Chefs.", "gesagt")
    regel = ablage.lege_an(chef, "firma", "regel", "Angebote über 5.000 € gibt die Geschäftsführung frei.", "gesagt")
    ablage.lege_an(chef, "firma", "regel", "Noch nicht beschlossen.", "nebenbei")
    assert ablage.entscheide(chef, regel, True) is None                 # ausdrücklich Gesagtes der Leitung gilt schon
    text = ablage.als_text(mitarbeiter)
    assert "Über die Person, So schreibst und sprichst du:\n- Schreibt per Du." in text
    assert "Über die Firma, Regeln:\n- Angebote über 5.000 €" in text
    assert "Geheimes Ziel" not in text and "Noch nicht beschlossen" not in text
    assert ablage.als_text(personen["sued_inhaber"]) == ""


def test_leitung_ausdruecklich_gilt_sofort_nebenbei_und_mitarbeiter_bleiben_vorschlag(personen):
    chef, mitarbeiter = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    for herkunft in ("gesagt", "kennenlernen", "uebernommen", "getippt"):
        ablage.lege_an(chef, "firma", "regel", f"Regel aus {herkunft}.", herkunft)
    ablage.lege_an(chef, "firma", "regel", "Nebenbei gehört.", "nebenbei")
    ablage.lege_an(chef, "firma", "regel", "Im Meeting vorgeschlagen.", "meeting")
    ablage.lege_an(mitarbeiter, "firma", "regel", "Vom Mitarbeiter gesagt.", "gesagt")
    stand = ablage.liste(chef)
    assert len(stand["firma"]) == 4 and all(e["status"] == "gilt" for e in stand["firma"])
    assert [e["text"] for e in stand["vorschlaege"]] == ["Nebenbei gehört.", "Im Meeting vorgeschlagen.", "Vom Mitarbeiter gesagt."]


def test_aendern_loest_ab_und_vergessen_loescht_die_ganze_kette(personen):
    chef = personen["nord_inhaber"]
    eins = ablage.lege_an(chef, "ich", "stil", "Du schreibst per Du.", "gesagt", quelle="Gespräch vom 01.11.2026")
    assert ablage.aendere(chef, eins, "Du schreibst per Du.")                       # gleicher Text: nur bestätigt
    assert ablage.liste(chef)["ich"][0]["id"] == eins
    assert ablage.aendere(chef, eins, "Du schreibst Kunden per Sie.", "Gespräch vom 30.11.2026")
    jetzt = ablage.liste(chef)["ich"]
    assert [e["text"] for e in jetzt] == ["Du schreibst Kunden per Sie."] and jetzt[0]["quelle"] == "Gespräch vom 30.11.2026"
    alt = ablage.frueher(chef)
    assert [(e["text"], e["abgeloest_durch"]) for e in alt] == [("Du schreibst per Du.", jetzt[0]["id"])] and alt[0]["galt_bis"]
    assert not ablage.aendere(chef, eins, "Noch einmal")                           # Abgelöstes ändert man nicht
    zwei = ablage.lege_an(chef, "ich", "vorhaben", "Du führst das CRM ein.", "gesagt")
    assert ablage.bestaetige(chef, zwei) and ablage.beende(chef, zwei) and not ablage.beende(chef, zwei)
    assert len(ablage.frueher(chef)) == 2 and len(ablage.liste(chef)["ich"]) == 1
    assert ablage.loesche(chef, jetzt[0]["id"])
    assert [e["text"] for e in ablage.frueher(chef)] == ["Du führst das CRM ein."]   # die alte Fassung ist mit vergessen


def test_wissen_nennt_zeit_und_herkunft(personen):
    chef = personen["nord_inhaber"]
    assert ablage.als_text(chef) == ""
    ablage.lege_an(chef, "ich", "stil", "Du schreibst per Du.", "gesagt", quelle="Gespräch vom 28.11.2026")
    text = ablage.als_text(chef)
    assert text.startswith("Gedächtnis (in Klammern") and "- Du schreibst per Du. (seit " in text and ", Gespräch vom 28.11.2026)" in text


def test_gespraechskopf_erfaehrt_was_sich_zuletzt_geaendert_hat(personen):
    chef = personen["nord_inhaber"]
    buero = ablage.lege_an(chef, "ich", "person", "Dein Büro ist in Hannover.", "gesagt")
    messe = ablage.lege_an(chef, "ich", "vorhaben", "Du bereitest die Messe vor.", "gesagt")
    assert "Früher" not in ablage.als_text(chef)
    ablage.aendere(chef, buero, "Dein Büro ist in Göttingen.")
    ablage.beende(chef, messe)
    text = ablage.als_text(chef)
    assert "- Dein Büro ist in Göttingen. (seit " in text and "Früher, gilt nicht mehr" in text
    assert "- Dein Büro ist in Hannover. (galt bis " in text and "- Du bereitest die Messe vor. (galt bis " in text
    for nummer in range(ablage.FRUEHER_IM_GESPRAECH + 3):
        ablage.beende(chef, ablage.lege_an(chef, "ich", "ideen", f"Idee {nummer}", "gesagt"))
    assert ablage.als_text(chef).count("(galt bis ") == ablage.FRUEHER_IM_GESPRAECH                       # der Kern bleibt klein
    assert "Früher" not in ablage.als_text(personen["nord_mitarbeiter"])
