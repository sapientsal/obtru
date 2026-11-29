"""Briefings speichern und lesen. Jede Person sieht nur ihr eigenes."""

from datetime import date

from psycopg.types.json import Jsonb

from server.kern.tuer import firmen_verbindung

AUFHEBEN_TAGE = 30
SPALTEN = "id, stichtag, kopfzeile, text, punkte, quelle, erstellt_am, gehoert_am"


def speichere(konto: dict, stichtag: date, text: str, punkte: list[dict], quelle: str, kopfzeile: str = "") -> dict:
    """Legt das Briefing des Tages an oder ersetzt es. Ein neues Briefing gilt wieder als ungehört."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("DELETE FROM briefings WHERE konto_id = %s AND stichtag < %s::date - %s", (konto["id"], stichtag, AUFHEBEN_TAGE))
        return verbindung.execute(
            "INSERT INTO briefings (firma_id, konto_id, stichtag, kopfzeile, text, punkte, quelle) VALUES (%s, %s, %s, %s, %s, %s, %s) "
            "ON CONFLICT (konto_id, stichtag) DO UPDATE SET kopfzeile = EXCLUDED.kopfzeile, text = EXCLUDED.text, punkte = EXCLUDED.punkte, "
            f"quelle = EXCLUDED.quelle, erstellt_am = now(), gehoert_am = NULL RETURNING {SPALTEN}",
            (konto["firma_id"], konto["id"], stichtag, kopfzeile[:160], text[:2000], Jsonb(punkte), quelle)).fetchone()


def vom_tag(konto: dict, stichtag: date) -> dict | None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(f"SELECT {SPALTEN} FROM briefings WHERE konto_id = %s AND stichtag = %s",
                                  (konto["id"], stichtag)).fetchone()


def merke_gehoert(konto: dict, stichtag: date) -> bool:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("UPDATE briefings SET gehoert_am = coalesce(gehoert_am, now()) WHERE konto_id = %s AND stichtag = %s "
                                  "RETURNING id", (konto["id"], stichtag)).fetchone() is not None
