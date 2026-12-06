import uuid
from datetime import date

import pytest

from server.aufgaben import ablage
from server.kern import datenbank


def titel(konto):
    return [a["titel"] for a in ablage.liste(konto)]


def test_eigene_aufgabe_gilt_sofort_und_ist_fuer_die_leitung_sichtbar(personen):
    mitarbeiter, chef = personen["nord_mitarbeiter"], personen["nord_inhaber"]
    nummer = ablage.lege_an(mitarbeiter, "  Steuerberater   anrufen ", faellig_am=date(2026, 11, 27))
    aufgabe = ablage.liste(mitarbeiter)[0]
    assert (aufgabe["id"], aufgabe["titel"], aufgabe["status"], aufgabe["herkunft"], aufgabe["art"]) == (
        nummer, "Steuerberater anrufen", "offen", "getippt", "aufgabe")
    assert aufgabe["fuer_name"] == "mitarbeiter nord" and aufgabe["faellig_am"] == date(2026, 11, 27)
    assert titel(chef) == ["Steuerberater anrufen"]                       # die Leitung sieht alle
    assert titel(personen["sued_inhaber"]) == []                           # andere Firma sieht nichts


def test_mitarbeiter_sieht_nur_eigene_und_vergibt_nur_an_sich(personen):
    mitarbeiter, chef = personen["nord_mitarbeiter"], personen["nord_inhaber"]
    ablage.lege_an(chef, "Aufgabe des Chefs")
    ablage.lege_an(chef, "Preisliste schicken", fuer=mitarbeiter["id"])
    assert titel(mitarbeiter) == ["Preisliste schicken"]
    assert ablage.liste(mitarbeiter)[0]["von_name"] == "inhaber nord"
    with pytest.raises(ValueError, match="Leitung"):
        ablage.lege_an(mitarbeiter, "Chef soll das machen", fuer=chef["id"])
    with pytest.raises(ValueError, match="gibt es"):
        ablage.lege_an(chef, "Fremde Firma", fuer=personen["sued_mitarbeiter"]["id"])
    assert [p["name"] for p in ablage.personen(mitarbeiter)] == ["mitarbeiter nord"]
    assert [p["name"] for p in ablage.personen(chef)] == ["inhaber nord", "mitarbeiter nord"]


def test_abhaken_aendern_loeschen_nur_mit_recht(personen):
    mitarbeiter, chef, fremd = personen["nord_mitarbeiter"], personen["nord_inhaber"], personen["sued_inhaber"]
    vom_chef = ablage.lege_an(chef, "Preisliste schicken", fuer=mitarbeiter["id"])
    eigene = ablage.lege_an(mitarbeiter, "Eigene Sache")
    assert not ablage.aendere(mitarbeiter, vom_chef, {"titel": "Gekapert"}) and not ablage.loesche(mitarbeiter, vom_chef)
    assert not ablage.setze_erledigt(fremd, vom_chef, True) and not ablage.loesche(fremd, eigene)
    assert ablage.setze_erledigt(mitarbeiter, vom_chef, True)             # wer sie erledigen soll, hakt ab
    erledigt = next(a for a in ablage.liste(chef) if a["id"] == vom_chef)
    assert erledigt["status"] == "erledigt" and erledigt["erledigt_am"] is not None
    assert ablage.setze_erledigt(chef, vom_chef, False)
    assert next(a for a in ablage.liste(chef) if a["id"] == vom_chef)["erledigt_am"] is None
    assert ablage.aendere(mitarbeiter, eigene, {"titel": "Eigene Sache, neu", "faellig_am": date(2026, 12, 1)})
    assert ablage.aendere(chef, eigene, {"faellig_am": None})             # Frist entfernen, Titel bleibt
    assert [(a["titel"], a["faellig_am"]) for a in ablage.liste(mitarbeiter) if a["id"] == eigene] == [("Eigene Sache, neu", None)]
    with pytest.raises(ValueError):
        ablage.aendere(mitarbeiter, eigene, {"fuer": chef["id"]})
    assert ablage.aendere(chef, eigene, {"fuer": chef["id"]}) and titel(mitarbeiter) == ["Preisliste schicken", "Eigene Sache, neu"]
    assert ablage.loesche(mitarbeiter, eigene) and ablage.loesche(chef, vom_chef)
    assert not ablage.loesche(chef, uuid.uuid4())


def test_vorschlag_gehoert_der_person_aus_dem_gespraech(personen):
    mitarbeiter, chef = personen["nord_mitarbeiter"], personen["nord_inhaber"]
    nummer = ablage.lege_an(chef, "Patenmodell ausarbeiten", fuer=mitarbeiter["id"], herkunft="nebenbei", vorschlag=True)
    assert titel(mitarbeiter) == []                                        # gilt noch nicht
    assert ablage.liste(chef)[0]["status"] == "vorschlag"
    assert not ablage.setze_erledigt(chef, nummer, True)
    assert ablage.entscheide(mitarbeiter, nummer, True) is None
    assert ablage.entscheide(chef, nummer, True)["titel"] == "Patenmodell ausarbeiten"
    assert titel(mitarbeiter) == ["Patenmodell ausarbeiten"] and ablage.entscheide(chef, nummer, True) is None
    weg = ablage.lege_an(chef, "Doch nicht", herkunft="nebenbei", vorschlag=True)
    assert ablage.entscheide(chef, weg, False) and titel(chef) == ["Patenmodell ausarbeiten"]


def test_reihenfolge_und_alte_erledigte(personen):
    wer = personen["nord_inhaber"]
    ablage.lege_an(wer, "Ohne Frist")
    ablage.lege_an(wer, "Spaeter", faellig_am=date(2026, 12, 24))
    ablage.lege_an(wer, "Bald", faellig_am=date(2026, 11, 27))
    alt = ablage.lege_an(wer, "Laengst erledigt")
    neu = ablage.lege_an(wer, "Gerade erledigt")
    ablage.lege_an(wer, "Vorschlag", herkunft="nebenbei", vorschlag=True)
    ablage.setze_erledigt(wer, alt, True)
    ablage.setze_erledigt(wer, neu, True)
    with datenbank.system_verbindung() as verbindung:
        verbindung.execute("UPDATE aufgaben SET erledigt_am = now() - interval '30 days' WHERE id = %s", (alt,))
    assert titel(wer) == ["Vorschlag", "Bald", "Spaeter", "Ohne Frist", "Gerade erledigt"]


def test_falsche_eingaben_und_obergrenze(personen, monkeypatch):
    wer = personen["nord_inhaber"]
    for werte in ({"titel": "  "}, {"titel": "x" * 301}, {"titel": "x", "art": "idee"}, {"titel": "x", "herkunft": "erfunden"}):
        with pytest.raises(ValueError):
            ablage.lege_an(wer, **werte)
    monkeypatch.setattr(ablage, "MAX_OFFEN_JE_PERSON", 2)
    assert ablage.lege_an(wer, "a") and ablage.lege_an(wer, "b") and ablage.lege_an(wer, "c") is None


def test_text_fuer_das_gespraech_nennt_nur_eigene_offene(personen):
    mitarbeiter, chef = personen["nord_mitarbeiter"], personen["nord_inhaber"]
    ablage.lege_an(chef, "Vertrag pruefen", faellig_am=date(2026, 11, 27))
    ablage.lege_an(chef, "Bei WOBCOM nachfassen", art="zusage", herkunft="gesagt")
    ablage.lege_an(chef, "Sache des Mitarbeiters", fuer=mitarbeiter["id"])
    ablage.lege_an(chef, "Nur Vorschlag", herkunft="nebenbei", vorschlag=True)
    ablage.setze_erledigt(chef, ablage.lege_an(chef, "Schon fertig"), True)
    assert ablage.als_text(chef) == "- Vertrag pruefen (fällig am 27.11.2026)\n- Zusage: Bei WOBCOM nachfassen"
    assert ablage.als_text(personen["sued_inhaber"]) == ""
    assert isinstance(ablage.heute(), date)


def test_wartet_text_nennt_die_vorschlaege(personen):
    wer = personen["nord_inhaber"]
    ablage.lege_an(wer, "Schon offen")
    ablage.lege_an(wer, "Liste fertig machen", herkunft="nebenbei", vorschlag=True)
    assert ablage.wartet_text(wer) == "- Vorschlag für eine Aufgabe: Liste fertig machen"
    assert ablage.wartet_text(personen["nord_mitarbeiter"]) == ""


def test_ueberblick_fuer_das_mitdenken(personen):
    chef, mitarbeiter = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    ablage.lege_an(chef, "Bei WOBCOM nachfassen", art="zusage", faellig_am=date(2026, 11, 20))
    ablage.lege_an(chef, "Sache des Mitarbeiters", fuer=mitarbeiter["id"])
    ablage.lege_an(chef, "Nur Vorschlag", herkunft="nebenbei", vorschlag=True)
    ablage.setze_erledigt(chef, ablage.lege_an(chef, "Fertig"), True)
    blick = ablage.ueberblick(chef)
    assert sorted(a["titel"] for a in blick) == ["Bei WOBCOM nachfassen", "Nur Vorschlag"]
    zusage = next(a for a in blick if a["art"] == "zusage")
    assert zusage["faellig_am"] == "2026-11-20" and len(zusage["seit"]) == 10 and zusage["nur_vorschlag"] is False


def test_folgen_aus_anrufen_nur_zahlen_nur_leitung(personen):
    from datetime import date
    chef, mitarbeiter = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    erledigt = ablage.lege_an(mitarbeiter, "Angebot schicken", herkunft="anruf")
    ablage.setze_erledigt(mitarbeiter, erledigt, True)
    ablage.lege_an(mitarbeiter, "Rückruf", faellig_am=date(2020, 1, 1), herkunft="anruf")
    ablage.lege_an(mitarbeiter, "Später", faellig_am=date(2099, 1, 1), herkunft="anruf")
    ablage.lege_an(mitarbeiter, "Getippt", herkunft="getippt")
    assert ablage.folgen_aus_anrufen(chef, date(2020, 1, 1)) == {mitarbeiter["id"]: {"erledigt": 1, "offen": 2, "ueberfaellig": 1}}
    assert ablage.folgen_aus_anrufen(mitarbeiter, date(2020, 1, 1)) == {} and ablage.folgen_aus_anrufen(chef, date(2099, 1, 1)) == {}
