"""Einstellungen aus der Umgebung. Zugangsdaten stehen nie im Code."""

import os


def datenbank_adresse() -> str:
    adresse = os.environ.get("DATABASE_URL", "")
    if not adresse:
        raise RuntimeError("DATABASE_URL fehlt: Adresse der PostgreSQL-Datenbank")
    return adresse


def demo_anmeldung() -> bool:
    """Wahr nur in der Test-Umgebung: Demo-Konten zum direkten Anmelden."""
    return os.environ.get("DEMO_ANMELDUNG", "").strip().lower() in {"1", "ja", "true"}
