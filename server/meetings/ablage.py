"""Meetings und ihre Punkte lesen und ändern. Ein Meeting sieht nur, wer es gestartet hat."""

from datetime import date
from uuid import UUID

from psycopg.types.json import Jsonb

from server.kern.tuer import firmen_verbindung

ARTEN = ("nacherzaehlt", "vor_ort", "online", "anruf")
PUNKT_ARTEN = ("entscheidung", "aufgabe", "zusage", "vorschlag")
MAX_ZEICHEN = 600
MAX_PUNKTE = 60
_SPALTEN = "id, titel, art, status, dauer_sekunden, erstellt_am"


def lege_an(konto: dict, art: str, mitschrift: list[dict], status: str = "wird_sortiert", dauer_sekunden: int = 0) -> UUID:
    if art not in ARTEN:
        raise ValueError(f"Unbekannte Art: {art}")
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            "INSERT INTO meetings (firma_id, konto_id, art, status, mitschrift, dauer_sekunden) "
            "VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
            (konto["firma_id"], konto["id"], art, status, Jsonb(mitschrift), dauer_sekunden),
        ).fetchone()["id"]


def liste(konto: dict, hoechstens: int = 50) -> list[dict]:
    """Die eigenen Meetings, neueste zuerst, mit der Zahl ihrer Punkte."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            f"SELECT {_SPALTEN}, (SELECT count(*) FROM meeting_punkte p WHERE p.meeting_id = m.id) AS punkte "
            "FROM meetings m WHERE konto_id = %s ORDER BY erstellt_am DESC LIMIT %s",
            (konto["id"], hoechstens),
        ).fetchall()


def anrufe_ohne_freigabe(konto: dict) -> dict[UUID, int]:
    """Für die Übersicht der Leitung: je Person, wie viele ausgewertete Anrufe noch auf die Freigabe ihrer Punkte warten. Nur Zahlen."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeilen = verbindung.execute("SELECT konto_id, count(*) AS n FROM meetings m WHERE art = 'anruf' AND status = 'bereit' AND EXISTS "
                                    "(SELECT 1 FROM meeting_punkte p WHERE p.meeting_id = m.id) GROUP BY konto_id").fetchall()
    return {z["konto_id"]: z["n"] for z in zeilen}


def wartet_text(konto: dict) -> str:
    """Für den Gesprächskopf: Meetings, deren Ergebnis auf die Freigabe dieses Kontos wartet."""
    return "\n".join(f"- Meeting „{m['titel'] or 'ohne Titel'}“ vom {m['erstellt_am']:%d.%m.%Y}: Ergebnis prüfen und freigeben"
                     for m in liste(konto) if m["status"] == "bereit")


def _punkte(verbindung, meeting_id: UUID) -> list[dict]:
    return verbindung.execute(
        "SELECT p.id, p.art, p.text, p.fuer_konto_id, p.fuer_name, p.faellig_am, k.name AS person FROM meeting_punkte p "
        "LEFT JOIN konten k ON k.id = p.fuer_konto_id WHERE p.meeting_id = %s ORDER BY p.reihenfolge, p.id",
        (meeting_id,),
    ).fetchall()


def hole(konto: dict, meeting_id: UUID) -> dict | None:
    """Ein eigenes Meeting mit Mitschrift und Punkten."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        meeting = verbindung.execute(
            f"SELECT {_SPALTEN}, mitschrift FROM meetings WHERE id = %s AND konto_id = %s", (meeting_id, konto["id"])).fetchone()
        if meeting is not None:
            meeting["punkte"] = _punkte(verbindung, meeting_id)
    return meeting


def setze_ergebnis(konto: dict, meeting_id: UUID, titel: str, punkte: list[dict]) -> int:
    """Speichert, was der Arbeitskopf gefunden hat, und legt das Meeting zur Freigabe bereit."""
    gespeichert = 0
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        if verbindung.execute(
                "UPDATE meetings SET titel = %s, status = 'bereit', geaendert_am = now() "
                "WHERE id = %s AND konto_id = %s AND status = 'wird_sortiert' RETURNING id",
                (" ".join(titel.split())[:200], meeting_id, konto["id"])).fetchone() is None:
            return 0
        for punkt in punkte[:MAX_PUNKTE]:
            text = " ".join(str(punkt.get("text", "")).split())[:MAX_ZEICHEN]
            if not text or punkt.get("art") not in PUNKT_ARTEN:
                continue
            verbindung.execute(
                "INSERT INTO meeting_punkte (firma_id, meeting_id, art, text, fuer_konto_id, fuer_name, faellig_am, reihenfolge) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                (konto["firma_id"], meeting_id, punkt["art"], text, punkt.get("fuer"), str(punkt.get("fuer_name") or "")[:80],
                 punkt.get("faellig_am"), gespeichert))
            gespeichert += 1
    return gespeichert


def setze_status(konto: dict, meeting_id: UUID, status: str, nur_von: str | None = None) -> bool:
    """Ändert den Status. Mit nur_von gelingt das nur aus genau diesem Status heraus."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            "UPDATE meetings SET status = %s, geaendert_am = now() WHERE id = %s AND konto_id = %s "
            "AND (%s::text IS NULL OR status = %s) RETURNING id",
            (status, meeting_id, konto["id"], nur_von, nur_von)).fetchone() is not None


def setze_mitschrift(konto: dict, meeting_id: UUID, mitschrift: list[dict]) -> bool:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            "UPDATE meetings SET mitschrift = %s, geaendert_am = now() WHERE id = %s AND konto_id = %s RETURNING id",
            (Jsonb(mitschrift), meeting_id, konto["id"])).fetchone() is not None


def beende_aufnahme(konto: dict, meeting_id: UUID, mitschrift: list[dict], dauer_sekunden: int) -> bool:
    """Das Mithören ist vorbei: Mitschrift und Dauer festhalten, ab jetzt wird sortiert."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            "UPDATE meetings SET mitschrift = %s, dauer_sekunden = %s, status = 'wird_sortiert', geaendert_am = now() "
            "WHERE id = %s AND konto_id = %s AND status = 'laeuft' RETURNING id",
            (Jsonb(mitschrift), dauer_sekunden, meeting_id, konto["id"])).fetchone() is not None


def benenne_stimme(konto: dict, meeting_id: UUID, stimme: str, name: str = "", person: UUID | None = None) -> bool:
    """Gibt einer Stimme ("Stimme 2") einen Namen oder ordnet sie einer Person der Firma zu.

    Das ändert die Mitschrift und, solange noch nichts freigegeben ist, die Punkte dieser Stimme.
    """
    name = " ".join(name.split())[:80]
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        meeting = verbindung.execute(
            "SELECT mitschrift, status FROM meetings WHERE id = %s AND konto_id = %s FOR UPDATE", (meeting_id, konto["id"])).fetchone()
        if meeting is None:
            return False
        if person is not None:
            zeile = verbindung.execute("SELECT name FROM konten WHERE id = %s AND aktiv", (person,)).fetchone()
            if zeile is None:
                raise ValueError("Diese Person gibt es in deiner Firma nicht")
            name = zeile["name"]
        if not name or not any(z.get("wer") == stimme for z in meeting["mitschrift"]):
            raise ValueError("Diese Stimme gibt es in der Mitschrift nicht, oder der Name fehlt")
        neu = [{**z, "wer": name} if z.get("wer") == stimme else z for z in meeting["mitschrift"]]
        verbindung.execute("UPDATE meetings SET mitschrift = %s, geaendert_am = now() WHERE id = %s", (Jsonb(neu), meeting_id))
        if meeting["status"] == "bereit":
            verbindung.execute(
                "UPDATE meeting_punkte SET fuer_konto_id = %s, fuer_name = %s WHERE meeting_id = %s AND fuer_name = %s",
                (person, "" if person else name, meeting_id, stimme))
    return True


def _offenes_meeting(verbindung, konto: dict, meeting_id: UUID) -> bool:
    return verbindung.execute(
        "SELECT 1 FROM meetings WHERE id = %s AND konto_id = %s AND status = 'bereit' FOR UPDATE",
        (meeting_id, konto["id"])).fetchone() is not None


def aendere_punkt(konto: dict, meeting_id: UUID, punkt_id: UUID, aenderungen: dict) -> bool:
    """Ändert text, faellig_am oder fuer eines Punktes, solange das Meeting noch nicht freigegeben ist."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        if not _offenes_meeting(verbindung, konto, meeting_id):
            return False
        punkt = verbindung.execute(
            "SELECT text, faellig_am, fuer_konto_id, fuer_name FROM meeting_punkte WHERE id = %s AND meeting_id = %s",
            (punkt_id, meeting_id)).fetchone()
        if punkt is None:
            return False
        text = " ".join(str(aenderungen["text"]).split()) if "text" in aenderungen else punkt["text"]
        if not text or len(text) > MAX_ZEICHEN:
            raise ValueError(f"Ein Punkt braucht 1 bis {MAX_ZEICHEN} Zeichen")
        faellig: date | None = aenderungen["faellig_am"] if "faellig_am" in aenderungen else punkt["faellig_am"]
        fuer, name = punkt["fuer_konto_id"], punkt["fuer_name"]
        if "fuer" in aenderungen:
            fuer, name = aenderungen["fuer"], ""
            if fuer is not None and verbindung.execute("SELECT 1 FROM konten WHERE id = %s AND aktiv", (fuer,)).fetchone() is None:
                raise ValueError("Diese Person gibt es in deiner Firma nicht")
        verbindung.execute("UPDATE meeting_punkte SET text = %s, faellig_am = %s, fuer_konto_id = %s, fuer_name = %s WHERE id = %s",
                           (text, faellig, fuer, name, punkt_id))
    return True


def loesche_punkt(konto: dict, meeting_id: UUID, punkt_id: UUID) -> bool:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        if not _offenes_meeting(verbindung, konto, meeting_id):
            return False
        return verbindung.execute("DELETE FROM meeting_punkte WHERE id = %s AND meeting_id = %s RETURNING id",
                                  (punkt_id, meeting_id)).fetchone() is not None


def loesche(konto: dict, meeting_id: UUID) -> bool:
    """Löscht ein Meeting samt Mitschrift und Punkten. Was schon freigegeben wurde, bleibt bestehen."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("DELETE FROM meetings WHERE id = %s AND konto_id = %s RETURNING id",
                                  (meeting_id, konto["id"])).fetchone() is not None
