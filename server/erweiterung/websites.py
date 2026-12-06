"""Auf welchen Websites Obtru für eine Person allein arbeiten darf (Entscheidung 043, Scheibe 4). Ohne Eintrag fragt er."""

from server.erweiterung import regeln
from server.kern.tuer import firmen_verbindung


def modus(konto: dict, bereich: str) -> str:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = verbindung.execute("SELECT modus FROM erweiterung_websites WHERE konto_id = %s AND bereich = %s", (konto["id"], bereich)).fetchone()
    return zeile["modus"] if zeile else "fragen"


def setze(konto: dict, bereich: str, neu: str) -> None:
    """Stellt eine Website auf „allein“ oder zurück auf „fragen“ (dann fällt der Eintrag weg)."""
    if neu not in regeln.MODI or not 3 <= len(bereich) <= 253:
        raise ValueError("Das geht nicht")
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        if neu == "fragen":
            verbindung.execute("DELETE FROM erweiterung_websites WHERE konto_id = %s AND bereich = %s", (konto["id"], bereich))
        else:
            verbindung.execute("INSERT INTO erweiterung_websites (firma_id, konto_id, bereich, modus) VALUES (%s, %s, %s, %s) "
                               "ON CONFLICT (konto_id, bereich) DO UPDATE SET modus = EXCLUDED.modus, geaendert_am = now()",
                               (konto["firma_id"], konto["id"], bereich, neu))


def allein(konto: dict) -> list[str]:
    """Die Websites, auf denen Obtru allein arbeiten darf."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return [z["bereich"] for z in verbindung.execute("SELECT bereich FROM erweiterung_websites WHERE konto_id = %s AND modus = 'allein' "
                                                         "ORDER BY bereich", (konto["id"],)).fetchall()]
