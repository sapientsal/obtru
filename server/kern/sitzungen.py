"""Sitzungen: Wer angemeldet ist, bekommt einen geheimen Schlüssel."""

from datetime import datetime, timedelta, timezone

from server.kern.datenbank import firmen_verbindung, system_verbindung
from server.kern.konten import OEFFENTLICH
from server.kern.passwort import neuer_schluessel, schluessel_hash

GUELTIG = timedelta(days=30)


def eroeffne(konto: dict) -> str:
    schluessel = neuer_schluessel()
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute(
            "INSERT INTO sitzungen (firma_id, konto_id, schluessel_hash, laeuft_ab_am) VALUES (%s, %s, %s, %s)",
            (konto["firma_id"], konto["id"], schluessel_hash(schluessel),
             datetime.now(timezone.utc) + GUELTIG),
        )
    return schluessel


def finde_konto(schluessel: str) -> dict | None:
    """Das Konto zu einem gültigen Schlüssel. Die Firma ergibt sich erst hieraus."""
    spalten = ", ".join(f"k.{spalte.strip()}" for spalte in OEFFENTLICH.split(","))
    with system_verbindung() as verbindung:
        return verbindung.execute(
            f"SELECT {spalten} FROM sitzungen s JOIN konten k ON k.id = s.konto_id "
            "WHERE s.schluessel_hash = %s AND s.laeuft_ab_am > now()",
            (schluessel_hash(schluessel),),
        ).fetchone()


def beende(konto: dict, schluessel: str) -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute(
            "DELETE FROM sitzungen WHERE schluessel_hash = %s", (schluessel_hash(schluessel),)
        )
