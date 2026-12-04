from datetime import date, datetime, timedelta, timezone

import pytest

from server.anrufe import ablage, uebersicht
from server.aufgaben import ablage as aufgaben
from server.meetings import ablage as meetings
from tests.anrufe.beispiel import MITSCHRIFT


def anruf(gesamt=6, ergebnis="termin", phasen=None, einwaende=(), rede=45, fragen=6, verkaeufer="Stimme 1"):
    return {"auswertung": {"verkaeufer": verkaeufer, "gesamt": gesamt, "ergebnis": ergebnis, "kunde": "Herr Brandt",
                           "phasen": [{"phase": p, "note": n} for p, n in (phasen or {}).items()], "einwaende": [{"bewertung": e} for e in einwaende]},
            "kennzahlen": {"redeanteil": rede, "fragen": fragen} if rede is not None else {}}


def test_unter_drei_anrufen_keine_aussage():
    person = uebersicht.fasse("Tim", [anruf(2, "offen", {"nutzen": 1}, rede=90, fragen=0)] * 2, {"ueberfaellig": 4})
    assert (person["anrufe"], person["gesamt"], person["schwaechen"], person["staerken"], person["trend"]) == (2, 2.0, [], [], None)
    leer = uebersicht.fasse("Neu", [anruf(0, verkaeufer="")], {})
    assert leer["anrufe"] == 0 and leer["gesamt"] is None and leer["redeanteil"] is None


def test_schwaechen_und_staerken_rechnet_das_programm():
    anrufe = [anruf(4, "offen", {"bedarf": 5, "nutzen": 2, "abschluss": 0}, ("uebergangen", "uebergangen"), 70, 2),
              anruf(5, "offen", {"bedarf": 4, "nutzen": 3}, ("gut",), 66, 3), anruf(6, "termin", {"bedarf": 4, "nutzen": 3}, (), None)]
    person = uebersicht.fasse("Tim", anrufe, {"erledigt": 1, "offen": 2, "ueberfaellig": 2, "ohne_freigabe": 2})
    assert person["staerken"] == ["Bedarf erfragen: im Schnitt 4,3 von 5"]
    assert person["schwaechen"] == ["Nutzen zeigen: im Schnitt 2,7 von 5", "Redet selbst viel: 68 % Redeanteil", "Stellt wenige Fragen: im Schnitt 2,5 je Anruf",
                                    "Übergeht Einwände: 2 von 3", "Oft kein fester nächster Schritt: 2 von 3 Anrufen enden offen",
                                    "Folgeaufgaben aus Anrufen überfällig: 2", "2 Anrufe warten noch auf die Freigabe ihrer Folgeschritte"]
    assert person["ergebnisse"] == {"offen": 2, "termin": 1} and person["einwaende"] == {"gut": 1, "ausbaufaehig": 0, "uebergangen": 2} and person["gesamt"] == 5.0
    assert next(p for p in person["phasen"] if p["phase"] == "abschluss")["schnitt"] is None                      # eine 0 heißt: kam nicht vor
    assert "Brandt" not in str(person)
    assert uebersicht.fasse("Tim", [anruf(g) for g in (3, 4, 5, 6, 7, 8)], {})["trend"] == 3.0
    gut = uebersicht.fasse("Eva", [anruf(8, einwaende=("gut", "gut", "gut"))] * 3, {})
    assert gut["staerken"] == ["Löst Einwände gut: 9 von 9"] and gut["schwaechen"] == []


def test_team_zaehlt_je_person_und_nur_fuer_die_leitung(personen):
    chef, mitarbeiter = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    with pytest.raises(PermissionError):
        uebersicht.team(mitarbeiter)
    for _ in range(3):
        nummer = meetings.lege_an(mitarbeiter, "anruf", MITSCHRIFT, "bereit", 95)
        ablage.setze(mitarbeiter, nummer, "fertig", anruf()["auswertung"], anruf()["kennzahlen"])
    wartend = meetings.lege_an(mitarbeiter, "anruf", MITSCHRIFT)                                                  # sortiert, Punkte noch nicht freigegeben
    meetings.setze_ergebnis(mitarbeiter, wartend, "Anruf", [{"art": "aufgabe", "text": "Angebot schicken"}])
    ablage.setze(chef, meetings.lege_an(chef, "anruf", MITSCHRIFT, "bereit"), "laeuft")                           # noch nicht fertig: zählt nicht
    ablage.setze(personen["sued_inhaber"], meetings.lege_an(personen["sued_inhaber"], "anruf", MITSCHRIFT, "bereit"), "fertig", anruf()["auswertung"], {})
    aufgaben.lege_an(mitarbeiter, "Rückruf", faellig_am=date(2020, 1, 1), herkunft="anruf")
    aufgaben.lege_an(mitarbeiter, "Aus einem Meeting", faellig_am=date(2020, 1, 1), herkunft="meeting")
    team = uebersicht.team(chef, 30)
    assert [(p["name"], p["anrufe"]) for p in team["personen"]] == [("mitarbeiter nord", 3)]
    assert team["personen"][0]["folgen"] == {"erledigt": 0, "offen": 1, "ueberfaellig": 1, "ohne_freigabe": 1}
    assert uebersicht.team(chef, 30, datetime.now(timezone.utc) + timedelta(days=40))["personen"] == []           # außerhalb des Zeitraums
