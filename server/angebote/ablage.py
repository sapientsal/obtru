"""Angebotslisten und Einstellungen speichern. Jede Person sieht nur ihre eigenen Listen."""

from uuid import UUID

from psycopg.types.json import Jsonb

from server.kern.tuer import firmen_verbindung

UEBERSICHT = "id, name, typ, quelle, mail_betreff, eingegangen_am, zusammenfassung, fehler, length(daten) AS groesse"


def speichere(konto: dict, name: str, typ: str, daten: bytes, quelle: str, fahrzeuge: list[dict], zusammenfassung: dict,
              fehler: str = "", mail_kennung: str = "", mail_betreff: str = "", eingegangen_am=None) -> UUID | None:
    """Legt eine Liste an. Gibt None zurück, wenn dieselbe Liste aus derselben Mail schon da ist."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = verbindung.execute(
            "INSERT INTO angebot_listen (firma_id, konto_id, name, typ, daten, quelle, mail_kennung, mail_betreff, eingegangen_am, "
            "fahrzeuge, zusammenfassung, fehler) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, COALESCE(%s, now()), %s, %s, %s) "
            "ON CONFLICT (konto_id, mail_kennung, name) DO NOTHING RETURNING id",
            (konto["firma_id"], konto["id"], name[:200], typ[:100], daten, quelle, mail_kennung[:300], mail_betreff[:300], eingegangen_am,
             Jsonb(fahrzeuge), Jsonb(zusammenfassung), fehler[:300])).fetchone()
    return zeile["id"] if zeile else None


def schon_da(konto: dict, mail_kennung: str, name: str) -> bool:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("SELECT 1 FROM angebot_listen WHERE konto_id = %s AND mail_kennung = %s AND name = %s",
                                  (konto["id"], mail_kennung, name)).fetchone() is not None


def liste(konto: dict, hoechstens: int = 50) -> list[dict]:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(f"SELECT {UEBERSICHT} FROM angebot_listen WHERE konto_id = %s ORDER BY eingegangen_am DESC LIMIT %s",
                                  (konto["id"], hoechstens)).fetchall()


def hole(konto: dict, listen_id: UUID) -> dict | None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(f"SELECT {UEBERSICHT}, daten, fahrzeuge FROM angebot_listen WHERE id = %s AND konto_id = %s",
                                  (listen_id, konto["id"])).fetchone()


def loesche(konto: dict, listen_id: UUID) -> bool:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute("DELETE FROM angebot_listen WHERE id = %s AND konto_id = %s RETURNING id",
                                  (listen_id, konto["id"])).fetchone() is not None


def einstellungen(konto: dict) -> dict:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = verbindung.execute("SELECT listen_von, zuletzt_abgerufen_am FROM angebot_einstellungen WHERE konto_id = %s",
                                   (konto["id"],)).fetchone()
    return zeile or {"listen_von": "", "zuletzt_abgerufen_am": None}


def setze_einstellungen(konto: dict, listen_von: str | None = None, abgerufen: bool = False) -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute(
            "INSERT INTO angebot_einstellungen (konto_id, firma_id, listen_von, zuletzt_abgerufen_am) "
            "VALUES (%s, %s, COALESCE(%s, ''), CASE WHEN %s THEN now() END) ON CONFLICT (konto_id) DO UPDATE SET "
            "listen_von = COALESCE(%s, angebot_einstellungen.listen_von), "
            "zuletzt_abgerufen_am = CASE WHEN %s THEN now() ELSE angebot_einstellungen.zuletzt_abgerufen_am END",
            (konto["id"], konto["firma_id"], listen_von, abgerufen, listen_von, abgerufen))
