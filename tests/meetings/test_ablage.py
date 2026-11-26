import uuid
from datetime import date

import pytest

from server.meetings import ablage

MITSCHRIFT = [{"wer": "inhaber nord", "text": "Tim schickt bis Freitag die Preisliste."}]


def punkte(mitarbeiter):
    return [
        {"art": "entscheidung", "text": " Erst die Daten,   dann neue Funktionen. "},
        {"art": "aufgabe", "text": "Preisliste schicken", "fuer": mitarbeiter["id"], "faellig_am": date(2026, 11, 27)},
        {"art": "zusage", "text": "Auswertung schicken", "fuer_name": "Frau Petersen"},
        {"art": "erfunden", "text": "fällt weg"}, {"art": "aufgabe", "text": "   "},
    ]


def test_meeting_gehoert_nur_der_person(personen):
    chef, mitarbeiter = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    nummer = ablage.lege_an(chef, "nacherzaehlt", MITSCHRIFT)
    meeting = ablage.hole(chef, nummer)
    assert (meeting["status"], meeting["art"], meeting["mitschrift"], meeting["punkte"]) == ("wird_sortiert", "nacherzaehlt", MITSCHRIFT, [])
    assert [m["id"] for m in ablage.liste(chef)] == [nummer]
    assert ablage.hole(mitarbeiter, nummer) is None and ablage.liste(mitarbeiter) == []
    assert ablage.hole(personen["sued_inhaber"], nummer) is None
    assert not ablage.loesche(mitarbeiter, nummer) and not ablage.setze_status(mitarbeiter, nummer, "bereit")
    with pytest.raises(ValueError):
        ablage.lege_an(chef, "telefon", [])


def test_ergebnis_speichern_legt_zur_freigabe_bereit(personen):
    chef, mitarbeiter = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    nummer = ablage.lege_an(chef, "vor_ort", MITSCHRIFT)
    assert ablage.setze_ergebnis(mitarbeiter, nummer, "Gekapert", punkte(mitarbeiter)) == 0
    assert ablage.setze_ergebnis(chef, nummer, " Jour fixe  Vertrieb ", punkte(mitarbeiter)) == 3
    meeting = ablage.hole(chef, nummer)
    assert (meeting["titel"], meeting["status"]) == ("Jour fixe Vertrieb", "bereit") and ablage.liste(chef)[0]["punkte"] == 3
    erste, zweite, dritte = meeting["punkte"]
    assert erste["text"] == "Erst die Daten, dann neue Funktionen." and erste["person"] is None
    assert (zweite["person"], zweite["faellig_am"]) == ("mitarbeiter nord", date(2026, 11, 27))
    assert (dritte["art"], dritte["fuer_name"], dritte["fuer_konto_id"]) == ("zusage", "Frau Petersen", None)
    assert ablage.setze_ergebnis(chef, nummer, "Zweimal", punkte(mitarbeiter)) == 0      # nur einmal


def test_punkte_aendern_und_loeschen_nur_vor_der_freigabe(personen):
    chef, mitarbeiter = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    nummer = ablage.lege_an(chef, "vor_ort", MITSCHRIFT)
    ablage.setze_ergebnis(chef, nummer, "Jour fixe", punkte(mitarbeiter))
    erste, zweite, dritte = (p["id"] for p in ablage.hole(chef, nummer)["punkte"])
    assert not ablage.aendere_punkt(mitarbeiter, nummer, erste, {"text": "Gekapert"})
    assert not ablage.aendere_punkt(chef, nummer, uuid.uuid4(), {"text": "x"})
    assert ablage.aendere_punkt(chef, nummer, erste, {"text": "Neu gefasst."})
    assert ablage.aendere_punkt(chef, nummer, zweite, {"faellig_am": None, "fuer": None})
    assert ablage.aendere_punkt(chef, nummer, dritte, {"fuer": mitarbeiter["id"]})          # Person ersetzt den Namen
    with pytest.raises(ValueError):
        ablage.aendere_punkt(chef, nummer, erste, {"text": "  "})
    with pytest.raises(ValueError):
        ablage.aendere_punkt(chef, nummer, zweite, {"fuer": personen["sued_inhaber"]["id"]})
    a, b, c = ablage.hole(chef, nummer)["punkte"]
    assert a["text"] == "Neu gefasst." and (b["faellig_am"], b["fuer_konto_id"]) == (None, None)
    assert (c["person"], c["fuer_name"]) == ("mitarbeiter nord", "")
    assert not ablage.loesche_punkt(mitarbeiter, nummer, erste) and ablage.loesche_punkt(chef, nummer, erste)
    assert ablage.setze_status(chef, nummer, "freigegeben", nur_von="bereit")
    assert not ablage.setze_status(chef, nummer, "freigegeben", nur_von="bereit")
    assert not ablage.aendere_punkt(chef, nummer, zweite, {"text": "Zu spät"}) and not ablage.loesche_punkt(chef, nummer, zweite)
    assert ablage.loesche(chef, nummer) and ablage.hole(chef, nummer) is None and not ablage.loesche(chef, nummer)


def test_aufnahme_beenden_und_stimmen_benennen(personen):
    chef, mitarbeiter = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    nummer = ablage.lege_an(chef, "vor_ort", [], "laeuft")
    assert ablage.setze_mitschrift(chef, nummer, [{"wer": "Stimme 1", "text": "Zwischenstand"}])
    assert not ablage.setze_mitschrift(mitarbeiter, nummer, [])
    mitschrift = [{"wer": "Stimme 1", "text": "Ich schicke die Liste."}, {"wer": "Stimme 2", "text": "Ich rufe an."}]
    assert ablage.beende_aufnahme(chef, nummer, mitschrift, 754) and not ablage.beende_aufnahme(chef, nummer, [], 1)
    meeting = ablage.hole(chef, nummer)
    assert (meeting["status"], meeting["dauer_sekunden"], meeting["mitschrift"]) == ("wird_sortiert", 754, mitschrift)
    ablage.setze_ergebnis(chef, nummer, "Jour fixe", [
        {"art": "aufgabe", "text": "Liste schicken", "fuer_name": "Stimme 1"}, {"art": "aufgabe", "text": "Anrufen", "fuer_name": "Stimme 2"}])
    assert not ablage.benenne_stimme(mitarbeiter, nummer, "Stimme 1", "Tim")
    for falsch in ({"stimme": "Stimme 9", "name": "Tim"}, {"stimme": "Stimme 1", "name": " "},
                   {"stimme": "Stimme 1", "person": personen["sued_inhaber"]["id"]}):
        with pytest.raises(ValueError):
            ablage.benenne_stimme(chef, nummer, **falsch)
    assert ablage.benenne_stimme(chef, nummer, "Stimme 1", "Frau  Petersen")
    assert ablage.benenne_stimme(chef, nummer, "Stimme 2", person=mitarbeiter["id"])
    meeting = ablage.hole(chef, nummer)
    assert [z["wer"] for z in meeting["mitschrift"]] == ["Frau Petersen", "mitarbeiter nord"]
    erste, zweite = meeting["punkte"]
    assert (erste["fuer_name"], erste["fuer_konto_id"]) == ("Frau Petersen", None)
    assert (zweite["fuer_name"], zweite["person"]) == ("", "mitarbeiter nord")


def test_wartet_text_nennt_bereite_meetings(personen):
    chef = personen["nord_inhaber"]
    nummer = ablage.lege_an(chef, "vor_ort", [{"wer": "x", "text": "y"}])
    assert ablage.wartet_text(chef) == ""
    ablage.setze_ergebnis(chef, nummer, "Jour fixe", [{"art": "aufgabe", "text": "Liste schicken"}])
    text = ablage.wartet_text(chef)
    assert text.startswith("- Meeting „Jour fixe“ vom ") and text.endswith(": Ergebnis prüfen und freigeben")
