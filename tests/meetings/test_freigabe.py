from datetime import date

from server.aufgaben import ablage as aufgaben
from server.gedaechtnis import ablage as gedaechtnis
from server.meetings import ablage, freigabe


def bereites_meeting(konto, andere):
    nummer = ablage.lege_an(konto, "vor_ort", [{"wer": "x", "text": "y"}])
    ablage.setze_ergebnis(konto, nummer, "Jour fixe", [
        {"art": "entscheidung", "text": "Erst die Daten, dann neue Funktionen."},
        {"art": "vorschlag", "text": "Neue Partner bekommen einen Paten."},
        {"art": "aufgabe", "text": "Preisliste schicken", "fuer": andere["id"], "faellig_am": date(2026, 11, 27)},
        {"art": "aufgabe", "text": "Auswertung schicken", "fuer_name": "Frau Petersen"},
        {"art": "zusage", "text": "Bei WOBCOM melden"},
    ])
    return nummer


def test_leitung_gibt_frei_entscheidung_gilt_vorschlag_bleibt_vorschlag(personen):
    chef, mitarbeiter = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    nummer = bereites_meeting(chef, mitarbeiter)
    assert freigabe.gib_frei(mitarbeiter, nummer) is None
    assert freigabe.gib_frei(chef, nummer) == {"aufgaben": 2, "zusagen": 1, "entscheidungen": 1, "vorschlaege": 1, "uebersprungen": 0}
    assert freigabe.gib_frei(chef, nummer) is None                        # nur einmal
    assert ablage.hole(chef, nummer)["status"] == "freigegeben"
    wissen = gedaechtnis.liste(chef)
    assert [(e["art"], e["text"], e["herkunft"]) for e in wissen["firma"]] == [
        ("entscheidung", "Erst die Daten, dann neue Funktionen.", "meeting")]
    assert [e["text"] for e in wissen["vorschlaege"]] == ["Neue Partner bekommen einen Paten."]
    alle = {a["titel"]: a for a in aufgaben.liste(chef)}
    assert set(alle) == {"Preisliste schicken", "Frau Petersen: Auswertung schicken", "Bei WOBCOM melden"}
    assert alle["Preisliste schicken"]["fuer_name"] == "mitarbeiter nord" and alle["Preisliste schicken"]["faellig_am"] == date(2026, 11, 27)
    assert alle["Bei WOBCOM melden"]["art"] == "zusage" and all(a["herkunft"] == "meeting" and a["status"] == "offen" for a in alle.values())
    assert [a["titel"] for a in aufgaben.liste(mitarbeiter)] == ["Preisliste schicken"]


def test_mitarbeiter_gibt_frei_alles_firmenwissen_bleibt_vorschlag_und_fremde_aufgaben_bei_ihm(personen):
    chef, mitarbeiter = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    nummer = bereites_meeting(mitarbeiter, chef)
    assert freigabe.gib_frei(mitarbeiter, nummer)["uebersprungen"] == 0
    assert gedaechtnis.liste(mitarbeiter)["firma"] == [] and len(gedaechtnis.liste(chef)["vorschlaege"]) == 2
    eigene = aufgaben.liste(mitarbeiter)
    assert "inhaber nord: Preisliste schicken" in [a["titel"] for a in eigene]
    assert all(a["fuer_konto_id"] == mitarbeiter["id"] for a in eigene)


def test_aufgaben_aus_einem_anruf_tragen_die_herkunft_anruf(personen):
    chef = personen["nord_inhaber"]
    nummer = ablage.lege_an(chef, "anruf", [{"wer": "x", "text": "y"}])
    ablage.setze_ergebnis(chef, nummer, "Anruf", [{"art": "zusage", "text": "Angebot schicken"}])
    assert freigabe.gib_frei(chef, nummer)["zusagen"] == 1
    assert [(a["titel"], a["herkunft"]) for a in aufgaben.liste(chef)] == [("Angebot schicken", "anruf")]
    assert ablage.anrufe_ohne_freigabe(chef) == {}
