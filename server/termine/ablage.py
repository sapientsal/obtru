"""Terminvorschläge speichern und lesen. Jede Person sieht nur ihre eigenen."""

from uuid import UUID

from psycopg.types.json import Jsonb

from server.kern.tuer import firmen_verbindung

SPALTEN = ("id, aktion, titel, beginn, ende, ganztag, ort, teilnehmer, notiz, bezug_fremd_id, bezug_titel, kalender, ueberschneidungen, "
           "status, freigabe_id, fremd_id, fehler, erstellt_am, erledigt_am")
AENDERBAR = ("titel", "beginn", "ende", "ganztag", "ort", "teilnehmer", "notiz")


def lege_an(konto: dict, vorschlag: dict, kalender: str, ueberschneidungen: list[dict]) -> dict:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            "INSERT INTO termin_vorschlaege (firma_id, konto_id, aktion, titel, beginn, ende, ganztag, ort, teilnehmer, notiz, bezug_fremd_id, "
            f"bezug_titel, kalender, ueberschneidungen) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING {SPALTEN}",
            (konto["firma_id"], konto["id"], vorschlag["aktion"], vorschlag["titel"][:200], vorschlag["beginn"], vorschlag["ende"],
             vorschlag.get("ganztag", False), vorschlag.get("ort", "")[:200], vorschlag.get("teilnehmer", []), vorschlag.get("notiz", "")[:2000],
             vorschlag.get("bezug_fremd_id", ""), vorschlag.get("bezug_titel", "")[:200], kalender, Jsonb(ueberschneidungen))).fetchone()


def hole(konto: dict, vorschlag_id: UUID) -> dict | None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(f"SELECT {SPALTEN} FROM termin_vorschlaege WHERE id = %s AND konto_id = %s",
                                  (vorschlag_id, konto["id"])).fetchone()


def liste(konto: dict, tage: int = 7) -> list[dict]:
    """Was wartet, dazu was in den letzten Tagen erledigt wurde."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            f"SELECT {SPALTEN} FROM termin_vorschlaege WHERE konto_id = %s AND (status = 'wartet' OR erstellt_am > now() - make_interval(days => %s)) "
            "ORDER BY (status = 'wartet') DESC, erstellt_am DESC LIMIT 30", (konto["id"], tage)).fetchall()


def aendere(konto: dict, vorschlag_id: UUID, felder: dict) -> dict | None:
    """Ändert einen wartenden Vorschlag vor dem Ja (etwa die Uhrzeit)."""
    felder = {k: v for k, v in felder.items() if k in AENDERBAR}
    if not felder:
        return hole(konto, vorschlag_id)
    setzen = ", ".join(f"{k} = %({k})s" for k in felder)
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(f"UPDATE termin_vorschlaege SET {setzen} WHERE id = %(id)s AND konto_id = %(konto)s AND status = 'wartet' "
                                  f"RETURNING {SPALTEN}", {**felder, "id": vorschlag_id, "konto": konto["id"]}).fetchone()


def setze_freigabe(konto: dict, vorschlag_id: UUID, freigabe_id: UUID) -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("UPDATE termin_vorschlaege SET freigabe_id = %s WHERE id = %s AND konto_id = %s", (freigabe_id, vorschlag_id, konto["id"]))


def schliesse_ab(konto: dict, vorschlag_id: UUID, status: str, fremd_id: str = "", fehler: str = "") -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("UPDATE termin_vorschlaege SET status = %s, fremd_id = coalesce(nullif(%s, ''), fremd_id), fehler = %s, "
                           "erledigt_am = CASE WHEN %s = 'fehler' THEN NULL ELSE now() END WHERE id = %s AND konto_id = %s",
                           (status, fremd_id, fehler[:500], status, vorschlag_id, konto["id"]))
