"""Gemeinsame Vorbereitung: eine frische Test-Datenbank pro Testlauf.

Braucht TEST_DATABASE_URL, z. B. postgresql://postgres:lokal@127.0.0.1:5432/postgres
"""

import os
import uuid

import psycopg
import pytest

from server.kern import bremse, datenbank, migration


@pytest.fixture(scope="session")
def _datenbank():
    haupt = os.environ.get("TEST_DATABASE_URL")
    if not haupt:
        pytest.fail("TEST_DATABASE_URL fehlt. Die Tests brauchen eine echte PostgreSQL-Datenbank.")
    name = f"obtru_test_{uuid.uuid4().hex[:10]}"
    with psycopg.connect(haupt, autocommit=True) as verbindung:
        verbindung.execute(f"CREATE DATABASE {name}")
    info = psycopg.conninfo.conninfo_to_dict(haupt)
    info["dbname"] = name
    os.environ["DATABASE_URL"] = psycopg.conninfo.make_conninfo(**info)
    with datenbank.system_verbindung() as verbindung:
        migration.spiele_ein(verbindung)
    yield
    datenbank.schliesse_becken()
    with psycopg.connect(haupt, autocommit=True) as verbindung:
        verbindung.execute(f"DROP DATABASE {name} WITH (FORCE)")


@pytest.fixture
def db(_datenbank):
    """Leert vor jedem Test alle Daten."""
    with datenbank.system_verbindung() as verbindung:
        verbindung.execute("TRUNCATE firmen CASCADE")
    bremse.anmelde_bremse.leere()
    yield


@pytest.fixture
def zwei_firmen(db):
    """Zwei Testfirmen mit je einem Konto. Gibt ihre Kennungen zurück."""
    firmen = {}
    with datenbank.system_verbindung() as verbindung:
        for kurz in ("nord", "sued"):
            firma = verbindung.execute(
                "INSERT INTO firmen (name) VALUES (%s) RETURNING id", (f"Testfirma {kurz}",)
            ).fetchone()["id"]
            verbindung.execute(
                "INSERT INTO konten (firma_id, email, name, rolle, passwort_hash) "
                "VALUES (%s, %s, %s, 'inhaber', 'x')",
                (firma, f"inhaber@{kurz}.test", f"Inhaber {kurz}"),
            )
            firmen[kurz] = firma
    return firmen


@pytest.fixture
def personen(db):
    """Zwei Firmen mit Inhaber und Mitarbeiter. Schlüssel z. B. 'nord_inhaber'."""
    from server.kern import firmen, konten

    ergebnis = {}
    for kurz in ("nord", "sued"):
        firma = firmen.lege_firma_an(f"Firma {kurz}")
        for rolle in ("inhaber", "mitarbeiter"):
            email = f"{rolle}@{kurz}.test"
            konten.lege_konto_an(firma, email, f"{rolle} {kurz}", rolle, "ein-langes-passwort")
            ergebnis[f"{kurz}_{rolle}"] = konten.finde_fuer_anmeldung(email)
    return ergebnis


@pytest.fixture
def mit_vorlage(db):
    """Schaltet das Probe-Werkzeug ein und verbindet Werkzeuge mit Freigaben."""
    from server.freigaben import tuer as freigaben
    from server.werkzeuge import tuer as werkzeuge

    werkzeuge.lade_alle(mit_vorlage=True)
    freigaben.setze_ausfuehrer(werkzeuge.fuehre_freigegebenes_aus)
    yield
    werkzeuge.lade_alle()
    freigaben.setze_ausfuehrer(None)


@pytest.fixture(autouse=True)
def ohne_planschritte(monkeypatch):
    """Jeder Test beginnt ohne angemeldete Plan-Schritte. Wer sie braucht, meldet sie selbst an (oder startet die App)."""
    from server.agenten import plan

    monkeypatch.setattr(plan, "_arten", {})


@pytest.fixture(autouse=True)
def ohne_briefing_quellen(monkeypatch):
    """Jeder Test beginnt ohne angemeldete Briefing-Quellen. Wer sie braucht, meldet sie selbst an (oder startet die App)."""
    from server.briefing import quellen

    monkeypatch.setattr(quellen, "_quellen", {})


@pytest.fixture(autouse=True)
def ohne_kartenquellen(monkeypatch):
    """Jeder Test beginnt ohne Live-Quellen für die Karten. Wer sie braucht, meldet sie selbst an (oder startet die App)."""
    from server.kontakte import quellen

    monkeypatch.setattr(quellen, "_quellen", {})
