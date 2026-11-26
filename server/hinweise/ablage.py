"""Hinweise speichern und lesen. Einen Hinweis sieht nur die Person, für die er entstanden ist."""

from datetime import date
from uuid import UUID

from server.kern.tuer import firmen_verbindung

ARTEN = ("wartet", "vorhaben", "fokus", "widerspruch", "sonstiges")
MAX_AM_TAG = 4
WEG_BLEIBT_TAGE = 14


def ersetze(konto: dict, stichtag: date, hinweise: list[dict]) -> int:
    """Die neuen Hinweise des Tages treten an die Stelle der bisherigen offenen. Weggeräumte bleiben weggeräumt."""
    gespeichert = 0
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("DELETE FROM hinweise WHERE konto_id = %s AND (status = 'neu' OR erstellt_am < now() - make_interval(days => %s))",
                           (konto["id"], WEG_BLEIBT_TAGE))
        for hinweis in hinweise[:MAX_AM_TAG]:
            titel, text = " ".join(str(hinweis.get("titel", "")).split())[:120], " ".join(str(hinweis.get("text", "")).split())[:600]
            if not titel or not text:
                continue
            verbindung.execute(
                # clock_timestamp statt now(): Innerhalb eines Vorgangs ist now() gleich, die Reihenfolge wäre sonst zufällig.
                "INSERT INTO hinweise (firma_id, konto_id, stichtag, art, titel, text, erstellt_am) "
                "VALUES (%s, %s, %s, %s, %s, %s, clock_timestamp())",
                (konto["firma_id"], konto["id"], stichtag, hinweis.get("art") if hinweis.get("art") in ARTEN else "sonstiges", titel, text))
            gespeichert += 1
    return gespeichert


def liste(konto: dict) -> list[dict]:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            "SELECT id, stichtag, art, titel, text FROM hinweise WHERE konto_id = %s AND status = 'neu' ORDER BY erstellt_am, id",
            (konto["id"],)).fetchall()


def weggeraeumte(konto: dict) -> list[str]:
    """Titel der Hinweise, die die Person zuletzt weggeräumt hat. Die soll Obtru nicht gleich wieder bringen."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return [zeile["titel"] for zeile in verbindung.execute(
            "SELECT titel FROM hinweise WHERE konto_id = %s AND status = 'weg' ORDER BY erstellt_am DESC LIMIT 20", (konto["id"],)).fetchall()]


def raeume_weg(konto: dict, hinweis_id: UUID) -> bool:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            "UPDATE hinweise SET status = 'weg' WHERE id = %s AND konto_id = %s AND status = 'neu' RETURNING id",
            (hinweis_id, konto["id"])).fetchone() is not None


def als_text(konto: dict) -> str:
    """Die offenen Hinweise als Text für den Gesprächskopf."""
    return "\n".join(f"- {hinweis['titel']}: {hinweis['text']}" for hinweis in liste(konto))
