import uuid
from datetime import UTC, datetime, timedelta

from server.archiv import ablage
from server.kern.tuer import firmen_verbindung

JETZT = datetime(2026, 11, 30, 9, 0, tzinfo=UTC)
GESPRAECH = [{"wer": "Du", "text": "Tim bekommt die Preisliste für die Corsa bis Freitag."},
             {"wer": "Obtru", "text": "Gut, ich lege dir eine Aufgabe dafür an."}]


def test_form_der_eintraege():
    assert ablage.eintraege_aus([{"role": "user", "content": " Hallo "}, {"role": "assistant", "content": "Hi"}, {"role": "user", "content": ""}]) == [
        {"wer": "Du", "text": "Hallo"}, {"wer": "Obtru", "text": "Hi"}]
    assert ablage.eintraege_aus([{"wer": "Tim", "text": "Ja"}, {"text": "?"}]) == [{"wer": "Tim", "text": "Ja"}, {"wer": "Unbekannt", "text": "?"}]


def test_begriffe_ohne_fuellwoerter():
    assert ablage.begriffe("Was hab ich letzte Woche zu Tim und der Preisliste gesagt?") == ["Tim", "Preisliste"]
    assert ablage.begriffe("und oder aber") == []


def test_speichern_suchen_loeschen_und_nur_eigene(personen):
    chef, kollege = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    assert ablage.speichere(chef, "gespraech", [], JETZT) is None
    nummer = ablage.speichere(chef, "gespraech", GESPRAECH, JETZT)
    ablage.speichere(chef, "gespraech", [{"wer": "Du", "text": "Das Wetter ist schön."}], JETZT + timedelta(hours=1))
    ablage.setze_zusammenfassung(chef, nummer, "Preisliste für Tim", "Du hast Tim die Preisliste bis Freitag zugesagt.")
    assert [g["titel"] for g in ablage.liste(chef)] == ["", "Preisliste für Tim"]                 # neueste zuerst
    treffer = ablage.liste(chef, "Was war mit den Preislisten für Tim?")
    assert [t["id"] for t in treffer] == [nummer] and "«" in treffer[0]["auszug"]               # deutsche Wortformen finden sich
    assert ablage.liste(kollege, "Preisliste") == [] and ablage.hole(kollege, nummer) is None
    assert ablage.hole(chef, nummer)["eintraege"] == GESPRAECH
    assert not ablage.loesche(kollege, nummer) and ablage.loesche(chef, nummer)
    assert ablage.loesche_alle(chef) == 1 and ablage.liste(chef) == []


def test_altes_verschwindet_und_meetings_haengen_am_bezug(personen):
    chef, meeting = personen["nord_inhaber"], uuid.uuid4()
    ablage.speichere(chef, "gespraech", GESPRAECH, JETZT - timedelta(days=400))
    with firmen_verbindung(chef["firma_id"]) as verbindung:
        assert verbindung.execute("SELECT count(*) AS n FROM archiv_gespraeche").fetchone()["n"] == 1
    ablage.speichere(chef, "meeting", GESPRAECH, JETZT, "Jour fixe", meeting)
    ablage.speichere(chef, "meeting", GESPRAECH, JETZT, "Jour fixe neu", meeting)               # erneut sortiert: ersetzt
    assert [g["titel"] for g in ablage.liste(chef)] == ["Jour fixe neu"]                         # das alte von vor 400 Tagen ist weg
    ablage.loesche_bezug(chef, meeting)
    assert ablage.liste(chef) == []


def test_kurzfassungen_eines_zeitraums_ohne_wortlaut(personen):
    from datetime import datetime, timedelta, timezone
    chef, kollege = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    jetzt = datetime.now(timezone.utc)
    for konto, tage, titel in ((chef, 3, "Alt"), (chef, 1, "Neu"), (kollege, 1, "Fremd"), (chef, 40, "Zu alt")):
        nummer = ablage.speichere(konto, "gespraech", [{"wer": "Du", "text": "Geheimer Wortlaut"}], jetzt - timedelta(days=tage))
        ablage.setze_zusammenfassung(konto, nummer, titel, f"Kurzfassung {titel}")
    ablage.speichere(chef, "gespraech", [{"wer": "Du", "text": "Noch ohne Kurzfassung"}], jetzt - timedelta(days=2))
    gefunden = ablage.kurzfassungen(chef, jetzt - timedelta(days=10), jetzt)
    assert [g["titel"] for g in gefunden] == ["Alt", "Neu"] and "Wortlaut" not in str(gefunden) and gefunden[0]["zusammenfassung"] == "Kurzfassung Alt"
