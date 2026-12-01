"""Mails und Termine einer Person speichern und lesen. Sichtbar nur für die Person selbst."""

from datetime import date, datetime, timedelta
from uuid import UUID

from psycopg.types.json import Jsonb

from server.kern.tuer import firmen_verbindung

BEHALTE_TAGE = 30
WARTET_AB_TAGEN = 2          # erst danach gilt „du wartest auf Antwort“ als erwähnenswert
ARTEN = ("persoenlich", "rundschreiben", "automatisch", "unklar")


def bekannte(konto: dict, fremd_ids: list[str]) -> set[str]:
    """Welche dieser Mails schon gespeichert sind."""
    if not fremd_ids:
        return set()
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return {zeile["fremd_id"] for zeile in verbindung.execute(
            "SELECT fremd_id FROM post_mails WHERE konto_id = %s AND fremd_id = ANY(%s)", (konto["id"], fremd_ids)).fetchall()}


def ohne_anhang_angaben(konto: dict, fremd_ids: list[str]) -> list[str]:
    """Von diesen gespeicherten Mails die, bei denen noch keine Anhänge eingetragen sind."""
    if not fremd_ids:
        return []
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return [zeile["fremd_id"] for zeile in verbindung.execute(
            "SELECT fremd_id FROM post_mails WHERE konto_id = %s AND fremd_id = ANY(%s) AND anhaenge = '[]'::jsonb",
            (konto["id"], fremd_ids)).fetchall()]


def setze_anhaenge(konto: dict, fremd_id: str, anhaenge: list[dict]) -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("UPDATE post_mails SET anhaenge = %s WHERE konto_id = %s AND fremd_id = %s",
                           (Jsonb(anhaenge[:20]), konto["id"], fremd_id))


def neueste_zeit(konto: dict, verbindung_id: UUID | None = None, gmail: bool = False) -> datetime | None:
    """Die Zeit der jüngsten gespeicherten Mail eines Postfachs: Jedes wird ab seiner eigenen geholt.
    Ohne verbindung_id (ältere Aufrufe): getrennt nach Outlook und Gmail."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        if verbindung_id is not None:
            return verbindung.execute("SELECT max(zeit) AS zeit FROM post_mails WHERE konto_id = %s AND verbindung_id = %s",
                                      (konto["id"], verbindung_id)).fetchone()["zeit"]
        return verbindung.execute("SELECT max(zeit) AS zeit FROM post_mails WHERE konto_id = %s AND (fremd_id LIKE 'gmail:%%') = %s",
                                  (konto["id"], gmail)).fetchone()["zeit"]


def nach_fremd_id(konto: dict, fremd_id: str) -> dict | None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("SELECT id, fremd_id, faden, betreff, nachricht_id, verbindung_id FROM post_mails WHERE konto_id = %s AND fremd_id = %s",
                                  (konto["id"], fremd_id)).fetchone()


def speichere_mails(konto: dict, mails: list[dict], verbindung_id: UUID | None = None) -> int:
    """Speichert neue Mails mit ihrer Bewertung und dem Postfach, aus dem sie stammen. Alte fallen nach einiger Zeit heraus."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        neu = 0
        for mail in mails:
            neu += verbindung.execute(
                "INSERT INTO post_mails (firma_id, konto_id, fremd_id, ordner, faden, betreff, von_name, von_email, an, zeit, "
                "zusammenfassung, art, antwort_offen, anhaenge, nachricht_id, verbindung_id) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) "
                "ON CONFLICT (konto_id, fremd_id) DO NOTHING RETURNING id",
                (konto["firma_id"], konto["id"], mail["fremd_id"], mail["ordner"], mail["faden"], mail["betreff"][:300],
                 mail["von_name"][:120], mail["von_email"][:200], Jsonb(mail["an"][:20]), mail["zeit"],
                 mail.get("zusammenfassung", "")[:300], mail.get("art") if mail.get("art") in ARTEN else "unklar",
                 bool(mail.get("antwort_offen")), Jsonb(mail.get("anhaenge", [])[:20]), mail.get("nachricht_id", "")[:400], verbindung_id)).fetchone() is not None
        verbindung.execute("DELETE FROM post_mails WHERE konto_id = %s AND zeit < now() - make_interval(days => %s)",
                           (konto["id"], BEHALTE_TAGE))
    return neu


def ersetze_termine(konto: dict, termine: list[dict], verbindung_id: UUID | None = None) -> None:
    """Ersetzt die Termine eines Kalenders durch den frischen Stand. Die Termine anderer Postfächer bleiben stehen."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("DELETE FROM post_termine WHERE konto_id = %s AND verbindung_id IS NOT DISTINCT FROM %s", (konto["id"], verbindung_id))
        for termin in termine:
            verbindung.execute(
                "INSERT INTO post_termine (firma_id, konto_id, fremd_id, titel, beginn, ende, ganztag, ort, online, teilnehmer, verbindung_id) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                (konto["firma_id"], konto["id"], termin["fremd_id"], termin["titel"][:300], termin["beginn"], termin["ende"],
                 termin["ganztag"], termin["ort"][:200], termin["online"], Jsonb(termin["teilnehmer"]), verbindung_id))


def termine(konto: dict, von: date, tage: int = 1) -> list[dict]:
    """Die Termine ab einem Tag, der Reihe nach."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            "SELECT id, fremd_id, titel, beginn, ende, ganztag, ort, online, teilnehmer, verbindung_id FROM post_termine "
            "WHERE konto_id = %s AND beginn < %s AND ende > %s ORDER BY beginn, titel",
            (konto["id"], von + timedelta(days=tage), von)).fetchall()


_OFFEN = (
    "SELECT m.id, m.faden, m.betreff, m.von_name, m.von_email, m.an, m.zeit, m.zusammenfassung, m.anhaenge, m.verbindung_id FROM post_mails m "
    "WHERE m.konto_id = %(ich)s AND m.ordner = %(ordner)s AND m.antwort_offen AND m.zeit < now() - make_interval(days => %(ab)s) "
    # Erledigt ist es, sobald im selben Faden später etwas in die andere Richtung ging.
    "AND NOT EXISTS (SELECT 1 FROM post_mails a WHERE a.konto_id = m.konto_id AND a.faden = m.faden AND m.faden <> '' "
    "AND a.ordner <> m.ordner AND a.zeit > m.zeit) ORDER BY m.zeit DESC LIMIT %(hoechstens)s"
)


def warten_auf_mich(konto: dict, hoechstens: int = 12) -> list[dict]:
    """Eingegangene Mails, auf die noch keine Antwort hinausging."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(_OFFEN, {"ich": konto["id"], "ordner": "eingang", "ab": 0, "hoechstens": hoechstens}).fetchall()


def ich_warte_auf(konto: dict, hoechstens: int = 12) -> list[dict]:
    """Eigene Mails, auf die seit einigen Tagen keine Antwort kam."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(_OFFEN, {"ich": konto["id"], "ordner": "gesendet", "ab": WARTET_AB_TAGEN, "hoechstens": hoechstens}).fetchall()


def neueste(konto: dict, stunden: int = 24, hoechstens: int = 6) -> list[dict]:
    """Die zuletzt eingegangenen Mails, die neueste zuerst, egal ob sie eine Antwort brauchen."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            "SELECT id, faden, betreff, von_name, von_email, an, zeit, zusammenfassung, art, antwort_offen, anhaenge, verbindung_id FROM post_mails WHERE konto_id = %s AND "
            "ordner = 'eingang' AND zeit > now() - make_interval(hours => %s) ORDER BY zeit DESC LIMIT %s", (konto["id"], stunden, hoechstens)).fetchall()


def loesche_postfach(konto: dict, verbindung_id: UUID, adapter: str, haupt: bool) -> int:
    """Wenn ein Postfach getrennt oder sein Lesen ausgeschaltet wird: alles entfernen, was daraus gelesen wurde.
    haupt: beim Hauptpostfach auch Älteres, das noch kein Postfach eingetragen hat. Gibt die Zahl der Mails zurück."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        mails = verbindung.execute("DELETE FROM post_mails WHERE konto_id = %s AND (verbindung_id = %s OR (%s AND verbindung_id IS NULL "
                                   "AND (fremd_id LIKE 'gmail:%%') = %s))", (konto["id"], verbindung_id, haupt, adapter == "gmail")).rowcount
        if adapter != "gmail":
            verbindung.execute("DELETE FROM post_termine WHERE konto_id = %s AND (verbindung_id = %s OR (%s AND verbindung_id IS NULL))",
                               (konto["id"], verbindung_id, haupt))
    return mails
