"""Das Protokoll: Jede Aktion wird festgehalten.

Daraus entstehen später Kostenzählung, Fehlersuche und die Übersicht für den
Kunden. In die Einzelheiten gehören nie Passwörter oder Schlüssel.
"""

from uuid import UUID

from psycopg.types.json import Jsonb

from server.kern.datenbank import firmen_verbindung

ERGEBNISSE = ("ok", "fehler", "abgelehnt")


def protokolliere(
    firma_id: UUID,
    modul: str,
    aktion: str,
    konto_id: UUID | None = None,
    ergebnis: str = "ok",
    dauer_ms: int | None = None,
    kosten_mikro: int = 0,
    einzelheiten: dict | None = None,
) -> None:
    if ergebnis not in ERGEBNISSE:
        raise ValueError(f"Unbekanntes Ergebnis: {ergebnis}")
    with firmen_verbindung(firma_id) as verbindung:
        verbindung.execute(
            "INSERT INTO protokoll (firma_id, konto_id, modul, aktion, ergebnis, dauer_ms, kosten_mikro, einzelheiten) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            (firma_id, konto_id, modul, aktion, ergebnis, dauer_ms, kosten_mikro, Jsonb(einzelheiten or {})),
        )


def lies(konto: dict, anzahl: int = 50) -> list[dict]:
    """Der Inhaber sieht das Protokoll der Firma, alle anderen ihre eigenen Einträge."""
    bedingung, werte = ("", ()) if konto["rolle"] == "inhaber" else ("WHERE konto_id = %s", (konto["id"],))
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            f"SELECT id, konto_id, zeit, modul, aktion, ergebnis, dauer_ms, kosten_mikro, einzelheiten "
            f"FROM protokoll {bedingung} ORDER BY id DESC LIMIT %s",
            (*werte, max(1, min(anzahl, 200))),
        ).fetchall()
