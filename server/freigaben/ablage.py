"""Freigaben speichern und entscheiden.

Eine Freigabe gehört dem Konto, für das der Assistent arbeitet. Nur dieses
Konto sieht und entscheidet sie. Entschieden wird genau einmal.
"""

from uuid import UUID

from psycopg.types.json import Jsonb

from server.kern.tuer import firmen_verbindung

SPALTEN = "id, konto_id, werkzeug, titel, eingabe, status, ergebnis, erstellt_am, entschieden_am"


def beantrage(konto: dict, werkzeug: str, titel: str, eingabe: dict) -> UUID:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = verbindung.execute(
            "INSERT INTO freigaben (firma_id, konto_id, werkzeug, titel, eingabe) "
            "VALUES (%s, %s, %s, %s, %s) RETURNING id",
            (konto["firma_id"], konto["id"], werkzeug, titel, Jsonb(eingabe)),
        ).fetchone()
    return zeile["id"]


def liste(konto: dict, nur_offene: bool = True) -> list[dict]:
    offen = "AND status = 'offen'" if nur_offene else ""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            f"SELECT {SPALTEN} FROM freigaben WHERE konto_id = %s {offen} ORDER BY erstellt_am DESC LIMIT 100",
            (konto["id"],),
        ).fetchall()


def entscheide(konto: dict, freigabe_id: UUID, ja: bool) -> dict | None:
    """Setzt eine offene Freigabe auf freigegeben oder abgelehnt.

    Gibt None zurück, wenn es sie nicht gibt, sie jemand anderem gehört oder
    schon entschieden ist. So wird nichts doppelt ausgeführt.
    """
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            f"UPDATE freigaben SET status = %s, entschieden_am = now() "
            f"WHERE id = %s AND konto_id = %s AND status = 'offen' RETURNING {SPALTEN}",
            ("freigegeben" if ja else "abgelehnt", freigabe_id, konto["id"]),
        ).fetchone()


def schliesse_ab(konto: dict, freigabe_id: UUID, gelungen: bool, ergebnis: dict) -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute(
            "UPDATE freigaben SET status = %s, ergebnis = %s WHERE id = %s AND status = 'freigegeben'",
            ("ausgefuehrt" if gelungen else "fehlgeschlagen", Jsonb(ergebnis), freigabe_id),
        )
