"""Spielt die Tabellen-Dateien (server/*/tabellen/*.sql) einmalig ein.

Reihenfolge nach Dateiname, deshalb die laufende Nummer vorn.
"""

from pathlib import Path

from psycopg import Connection

SERVER_ORDNER = Path(__file__).resolve().parent.parent
STAND_DATEI = "000_schema_stand.sql"
SPERRE = 7421001


def tabellen_dateien(server_ordner: Path = SERVER_ORDNER) -> list[Path]:
    return sorted(server_ordner.glob("**/tabellen/*.sql"), key=lambda pfad: pfad.name)


def pruefe_rechte(verbindung: Connection) -> None:
    """Die Server-Verbindung muss die Firmentrennung verwalten dürfen."""
    zeile = verbindung.execute(
        "SELECT rolsuper OR rolbypassrls AS darf FROM pg_roles WHERE rolname = current_user"
    ).fetchone()
    if not zeile or not zeile["darf"]:
        raise RuntimeError(
            "Der Datenbank-Benutzer aus DATABASE_URL braucht Verwaltungsrechte "
            "(in Coolify der Standard-Benutzer 'postgres')."
        )


def spiele_ein(verbindung: Connection, server_ordner: Path = SERVER_ORDNER) -> list[str]:
    """Spielt alle neuen Dateien ein und gibt ihre Namen zurück."""
    pruefe_rechte(verbindung)
    verbindung.execute("SELECT pg_advisory_xact_lock(%s)", (SPERRE,))
    dateien = tabellen_dateien(server_ordner)
    for datei in dateien:
        if datei.name == STAND_DATEI:
            verbindung.execute(datei.read_text(encoding="utf-8"))
    erledigt = {zeile["datei"] for zeile in verbindung.execute("SELECT datei FROM schema_stand")}
    neu: list[str] = []
    for datei in dateien:
        if datei.name == STAND_DATEI or datei.name in erledigt:
            continue
        verbindung.execute(datei.read_text(encoding="utf-8"))
        verbindung.execute("INSERT INTO schema_stand (datei) VALUES (%s)", (datei.name,))
        neu.append(datei.name)
    return neu
