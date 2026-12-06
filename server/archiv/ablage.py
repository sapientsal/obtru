"""Das Gesprächsarchiv speichern, durchsuchen und löschen. Jede Person sieht nur ihre eigenen Gespräche."""

import re
from datetime import datetime
from uuid import UUID

from psycopg.types.json import Jsonb

from server.kern.tuer import firmen_verbindung

AUFHEBEN_TAGE = 365                 # Entscheidung 037: der Wortlaut 12 Monate, das Gelernte bleibt
HOECHSTENS_EINTRAEGE = 400
WORT = re.compile(r"[\wÄÖÜäöüß]{3,}")
FUELLWOERTER = {
    "und", "oder", "aber", "der", "die", "das", "den", "dem", "des", "ein", "eine", "einen", "einem", "einer", "ich", "du", "er", "sie",
    "wir", "ihr", "mir", "mich", "dir", "dich", "uns", "was", "wie", "wann", "wer", "wo", "warum", "hab", "habe", "hast", "hat", "haben",
    "hatte", "hatten", "ist", "sind", "war", "waren", "bin", "noch", "mal", "nochmal", "schon", "auch", "nur", "doch", "denn", "dann",
    "mit", "von", "vom", "zum", "zur", "für", "über", "auf", "aus", "bei", "nach", "vor", "seit", "letzte", "letzten", "letzter",
    "woche", "gesagt", "gesprochen", "erzählt", "gestern", "heute", "neulich", "damals", "nicht", "kein", "keine", "weißt", "weisst",
    "obtru", "bitte", "kannst", "sagen", "sag", "nachschauen", "gespräch", "gesprächen", "früher", "früheren", "unseren", "unserem",
}


def eintraege_aus(mitschrift: list[dict], du: str = "Du") -> list[dict]:
    """Macht aus einer Mitschrift (role/content aus dem Gespräch oder wer/text aus dem Meeting) unsere Form {wer, text}."""
    ergebnis = []
    for teil in mitschrift[-HOECHSTENS_EINTRAEGE:]:
        if "role" in teil:
            ergebnis.append({"wer": du if teil["role"] == "user" else "Obtru", "text": str(teil.get("content", "")).strip()})
        else:
            ergebnis.append({"wer": str(teil.get("wer", "")).strip() or "Unbekannt", "text": str(teil.get("text", "")).strip()})
    return [e for e in ergebnis if e["text"]]


def speichere(konto: dict, art: str, eintraege: list[dict], beginn: datetime, titel: str = "", bezug_id: UUID | None = None) -> UUID | None:
    """Legt ein Gespräch im Archiv ab. Ohne Inhalt geschieht nichts. Räumt dabei Altes auf."""
    if not eintraege:
        return None
    volltext = "\n".join(f"{e['wer']}: {e['text']}" for e in eintraege)
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("DELETE FROM archiv_gespraeche WHERE konto_id = %s AND beginn < now() - make_interval(days => %s)",
                           (konto["id"], AUFHEBEN_TAGE))
        if bezug_id:
            verbindung.execute("DELETE FROM archiv_gespraeche WHERE konto_id = %s AND bezug_id = %s", (konto["id"], bezug_id))
        return verbindung.execute(
            "INSERT INTO archiv_gespraeche (firma_id, konto_id, art, titel, eintraege, volltext, bezug_id, beginn) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
            (konto["firma_id"], konto["id"], art, titel[:200], Jsonb(eintraege), volltext[:200000], bezug_id, beginn)).fetchone()["id"]


def setze_zusammenfassung(konto: dict, nummer: UUID, titel: str, zusammenfassung: str) -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("UPDATE archiv_gespraeche SET titel = CASE WHEN titel = '' THEN %s ELSE titel END, zusammenfassung = %s "
                           "WHERE id = %s AND konto_id = %s", (titel.strip()[:200], zusammenfassung.strip()[:1000], nummer, konto["id"]))


def begriffe(frage: str) -> list[str]:
    """Die Suchwörter einer Frage: ohne Füllwörter, höchstens acht."""
    gesehen: list[str] = []
    for wort in WORT.findall(frage):
        if wort.lower() not in FUELLWOERTER and wort.lower() not in (g.lower() for g in gesehen):
            gesehen.append(wort)
    return gesehen[:8]


def liste(konto: dict, suche: str = "", hoechstens: int = 30) -> list[dict]:
    """Die eigenen Gespräche, neueste zuerst. Mit suche: nur passende, die besten zuerst, mit einem Auszug."""
    worte = begriffe(suche) if suche.strip() else []
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        if not worte:
            return verbindung.execute(
                "SELECT id, art, titel, zusammenfassung, beginn, jsonb_array_length(eintraege) AS beitraege, '' AS auszug "
                "FROM archiv_gespraeche WHERE konto_id = %s ORDER BY beginn DESC LIMIT %s", (konto["id"], hoechstens)).fetchall()
        anfrage = " or ".join(worte)
        return verbindung.execute(
            "SELECT id, art, titel, zusammenfassung, beginn, jsonb_array_length(eintraege) AS beitraege, "
            "ts_headline('german', volltext, q, 'MaxWords=30, MinWords=12, StartSel=«, StopSel=»') AS auszug "
            "FROM archiv_gespraeche, websearch_to_tsquery('german', %s) q WHERE konto_id = %s AND suchtext @@ q "
            "ORDER BY ts_rank(suchtext, q) DESC, beginn DESC LIMIT %s", (anfrage, konto["id"], hoechstens)).fetchall()


def kurzfassungen(konto: dict, von: datetime, bis: datetime, hoechstens: int = 150) -> list[dict]:
    """Titel und Kurzfassung der eigenen Gespräche eines Zeitraums, die ältesten zuerst (ohne Wortlaut). Für die Chronik."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            "SELECT art, titel, zusammenfassung, beginn FROM archiv_gespraeche WHERE konto_id = %s AND beginn >= %s AND beginn < %s "
            "AND (titel <> '' OR zusammenfassung <> '') ORDER BY beginn LIMIT %s", (konto["id"], von, bis, hoechstens)).fetchall()


def hole(konto: dict, nummer: UUID) -> dict | None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("SELECT id, art, titel, zusammenfassung, eintraege, beginn, bezug_id FROM archiv_gespraeche "
                                  "WHERE id = %s AND konto_id = %s", (nummer, konto["id"])).fetchone()


def loesche(konto: dict, nummer: UUID) -> bool:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("DELETE FROM archiv_gespraeche WHERE id = %s AND konto_id = %s RETURNING id",
                                  (nummer, konto["id"])).fetchone() is not None


def loesche_bezug(konto: dict, bezug_id: UUID) -> None:
    """Wird ein Meeting gelöscht, verschwindet es auch aus dem Archiv."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("DELETE FROM archiv_gespraeche WHERE konto_id = %s AND bezug_id = %s", (konto["id"], bezug_id))


def loesche_alle(konto: dict) -> int:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return len(verbindung.execute("DELETE FROM archiv_gespraeche WHERE konto_id = %s RETURNING id", (konto["id"],)).fetchall())
