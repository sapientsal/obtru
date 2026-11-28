"""Kennzahlen speichern und lesen. Jede Person hat ihren eigenen Verlauf, aus ihrem eigenen CRM-Zugang."""

from datetime import date, timedelta
from decimal import Decimal

from server.kern.tuer import firmen_verbindung


def speichere(konto: dict, werte: list[dict]) -> int:
    """werte: schluessel, tag, wert, quelle. Dieselbe Kennzahl für denselben Tag wird überschrieben (der neueste Stand gilt)."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        for wert in werte:
            verbindung.execute(
                "INSERT INTO vertrieb_kennzahlen (firma_id, konto_id, schluessel, tag, wert, quelle) VALUES (%s, %s, %s, %s, %s, %s) "
                "ON CONFLICT (konto_id, schluessel, tag) DO UPDATE SET wert = EXCLUDED.wert, quelle = EXCLUDED.quelle, geholt_am = now()",
                (konto["firma_id"], konto["id"], wert["schluessel"], wert["tag"], Decimal(str(wert["wert"])), wert.get("quelle", "")[:500]))
    return len(werte)


def aktuell(konto: dict) -> dict[str, dict]:
    """Je Kennzahl der neueste Wert: tag, wert, geholt_am."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeilen = verbindung.execute(
            "SELECT DISTINCT ON (schluessel) schluessel, tag, wert, quelle, geholt_am FROM vertrieb_kennzahlen WHERE konto_id = %s "
            "ORDER BY schluessel, tag DESC, geholt_am DESC", (konto["id"],)).fetchall()
    return {zeile.pop("schluessel"): {**zeile, "wert": float(zeile["wert"])} for zeile in zeilen}


def verlauf(konto: dict, schluessel: str, bis: date, tage: int = 30) -> list[dict]:
    """Die Werte einer Kennzahl in den letzten Tagen bis einschließlich bis, ältester zuerst."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeilen = verbindung.execute(
            "SELECT tag, wert FROM vertrieb_kennzahlen WHERE konto_id = %s AND schluessel = %s AND tag > %s AND tag <= %s ORDER BY tag",
            (konto["id"], schluessel, bis - timedelta(days=tage), bis)).fetchall()
    return [{"tag": zeile["tag"], "wert": float(zeile["wert"])} for zeile in zeilen]


def zuletzt_erfasst(konto: dict):
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = verbindung.execute("SELECT zuletzt_am FROM vertrieb_erfassungen WHERE konto_id = %s", (konto["id"],)).fetchone()
    return zeile["zuletzt_am"] if zeile else None


def merke_erfassung(konto: dict, ergebnis: str) -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute(
            "INSERT INTO vertrieb_erfassungen (konto_id, firma_id, ergebnis) VALUES (%s, %s, %s) "
            "ON CONFLICT (konto_id) DO UPDATE SET zuletzt_am = now(), ergebnis = EXCLUDED.ergebnis",
            (konto["id"], konto["firma_id"], ergebnis[:300]))


def loesche_alles(konto: dict) -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("DELETE FROM vertrieb_kennzahlen WHERE konto_id = %s", (konto["id"],))
        verbindung.execute("DELETE FROM vertrieb_erfassungen WHERE konto_id = %s", (konto["id"],))
