"""Verbindung zur Datenbank. Hier sitzt die Firmentrennung.

firmen_verbindung(firma_id): der normale Weg. Die Verbindung arbeitet als
  Rolle obtru_app, für die PostgreSQL nur Zeilen der genannten Firma zeigt.
system_verbindung(): ohne Firmentrennung. Nur für Einspielen der Tabellen,
  Anmeldung (Konto suchen, bevor die Firma bekannt ist) und die Admin-Seite.
  Darf den Kern nie verlassen.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from uuid import UUID

from psycopg import Connection
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from server.kern.einstellungen import datenbank_adresse

APP_ROLLE = "obtru_app"
_becken: ConnectionPool | None = None


def becken() -> ConnectionPool:
    global _becken
    if _becken is None:
        _becken = ConnectionPool(
            datenbank_adresse(), min_size=1, max_size=10,
            kwargs={"row_factory": dict_row}, open=True,
        )
    return _becken


def schliesse_becken() -> None:
    global _becken
    if _becken is not None:
        _becken.close()
        _becken = None


@contextmanager
def system_verbindung() -> Iterator[Connection]:
    with becken().connection() as verbindung:
        yield verbindung


@contextmanager
def firmen_verbindung(firma_id: UUID) -> Iterator[Connection]:
    """Alles in diesem Block sieht und ändert nur Daten dieser einen Firma."""
    with becken().connection() as verbindung:
        verbindung.execute(f"SET LOCAL ROLE {APP_ROLLE}")
        verbindung.execute("SELECT set_config('obtru.firma_id', %s, true)", (str(UUID(str(firma_id))),))
        yield verbindung
