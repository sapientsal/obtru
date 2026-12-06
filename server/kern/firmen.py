"""Firmen anlegen, lesen und ihren Status setzen."""

from datetime import date
from uuid import UUID

from server.kern.datenbank import firmen_verbindung, system_verbindung
from server.kern.firmenstatus import STATUS


def lege_firma_an(
    name: str,
    status: str = "test",
    laeuft_ab_am: date | None = None,
    grenze_sprachminuten: int | None = None,
    grenze_ki_aufrufe: int | None = None,
    grenze_kosten_cent: int | None = None,
) -> UUID:
    with system_verbindung() as verbindung:
        zeile = verbindung.execute(
            "INSERT INTO firmen (name, status, laeuft_ab_am, grenze_sprachminuten, "
            "grenze_ki_aufrufe, grenze_kosten_cent) VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
            (name, status, laeuft_ab_am, grenze_sprachminuten, grenze_ki_aufrufe, grenze_kosten_cent),
        ).fetchone()
    return zeile["id"]


def lies_firma(firma_id: UUID) -> dict | None:
    with firmen_verbindung(firma_id) as verbindung:
        return verbindung.execute("SELECT * FROM firmen").fetchone()


def setze_status(firma_id: UUID, status: str, laeuft_ab_am: date | None = None) -> None:
    """Nur für Obtru selbst (Admin-Seite). Eine Firma kann das nicht."""
    if status not in STATUS:
        raise ValueError(f"Unbekannter Status: {status}")
    with system_verbindung() as verbindung:
        verbindung.execute(
            "UPDATE firmen SET status = %s, laeuft_ab_am = %s WHERE id = %s",
            (status, laeuft_ab_am, firma_id),
        )
