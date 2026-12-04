"""Die Auswertungen der Anrufe speichern und lesen. Eine Auswertung sieht nur, wer telefoniert hat."""

from datetime import datetime
from uuid import UUID

from psycopg.types.json import Jsonb

from server.kern.tuer import firmen_verbindung

STAENDE = ("laeuft", "fertig", "fehler", "zu_kurz")


def setze(konto: dict, meeting_id: UUID, status: str, auswertung: dict | None = None, kennzahlen: dict | None = None) -> None:
    """Legt die Auswertung zu einem Anruf an oder ersetzt sie."""
    if status not in STAENDE:
        raise ValueError(f"Unbekannter Stand: {status}")
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute(
            "INSERT INTO anruf_auswertungen (firma_id, konto_id, meeting_id, status, auswertung, kennzahlen) VALUES (%s, %s, %s, %s, %s, %s) "
            "ON CONFLICT (meeting_id) DO UPDATE SET status = EXCLUDED.status, auswertung = EXCLUDED.auswertung, kennzahlen = EXCLUDED.kennzahlen, "
            "geaendert_am = now() WHERE anruf_auswertungen.konto_id = EXCLUDED.konto_id",
            (konto["firma_id"], konto["id"], meeting_id, status, Jsonb(auswertung or {}), Jsonb(kennzahlen or {})))


def hole(konto: dict, meeting_id: UUID) -> dict | None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("SELECT status, auswertung, kennzahlen, geaendert_am FROM anruf_auswertungen WHERE meeting_id = %s AND konto_id = %s",
                                  (meeting_id, konto["id"])).fetchone()


def kurz(konto: dict) -> dict[UUID, dict]:
    """Für die Liste der Anrufe: je Anruf Stand, Gesamtnote, Kunde und Ergebnis."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeilen = verbindung.execute(
            "SELECT meeting_id, status, auswertung->>'gesamt' AS gesamt, auswertung->>'kunde' AS kunde, auswertung->>'ergebnis' AS ergebnis "
            "FROM anruf_auswertungen WHERE konto_id = %s", (konto["id"],)).fetchall()
    return {z["meeting_id"]: {"stand": z["status"], "gesamt": int(z["gesamt"]) if (z["gesamt"] or "").isdigit() else None, "kunde": z["kunde"] or "",
                              "ergebnis": z["ergebnis"] or ""} for z in zeilen}


def team(konto: dict, seit: datetime) -> list[dict]:
    """Für die Übersicht der Leitung: die fertigen Auswertungen der Firma seit dem Zeitpunkt, je mit dem Namen der Person.
    Wer daraus was sehen darf, entscheidet uebersicht.py: Wortlaut und Coaching-Text verlassen diese Liste nicht."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            "SELECT a.konto_id, k.name, a.auswertung, a.kennzahlen, a.erstellt_am FROM anruf_auswertungen a JOIN konten k ON k.id = a.konto_id "
            "WHERE a.status = 'fertig' AND a.erstellt_am >= %s AND k.aktiv ORDER BY a.erstellt_am", (seit,)).fetchall()
