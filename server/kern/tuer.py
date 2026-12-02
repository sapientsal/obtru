"""Die Tür des Kerns. Andere Module benutzen nur, was hier steht."""

import os

from server.kern import demo, migration
from server.kern.admin_wege import admin_zugang
from server.kern.bremse import Bremse
from server.kern.datenbank import firmen_verbindung, schliesse_becken, system_verbindung
from server.kern.einstellungen import demo_anmeldung
from server.kern.konten import kuerzlich_aktive as kuerzlich_aktive_konten
from server.kern.kosten import berechne as berechne_kosten
from server.kern.kosten import kosten_zuhoeren
from server.kern.passwort import neuer_schluessel, schluessel_hash
from server.kern.protokoll import protokolliere
from server.kern.tresor import TresorFehler, oeffne, verschliesse
from server.kern.tresor import bereit as tresor_bereit
from server.kern.verbrauch import buche as buche_verbrauch
from server.kern.verbrauch import grenze_erreicht
from server.kern.wege import router
from server.kern.zugang import aktuelles_konto, braucht_rolle, konto_aus_schluessel

__all__ = [
    "Bremse", "admin_zugang", "aktuelles_konto", "berechne_kosten", "braucht_rolle", "kosten_zuhoeren", "konto_aus_schluessel", "buche_verbrauch", "firmen_verbindung",
    "grenze_erreicht", "kuerzlich_aktive_konten", "neuer_schluessel", "schluessel_hash", "protokolliere", "demo_anmeldung", "router", "starte", "stoppe", "datenbank_vorhanden", "TresorFehler", "oeffne", "tresor_bereit", "verschliesse", "system_verbindung",
]


def datenbank_vorhanden() -> bool:
    return bool(os.environ.get("DATABASE_URL"))


def starte() -> None:
    """Beim Start des Servers: Tabellen einspielen, Demo-Konten anlegen."""
    if not datenbank_vorhanden():
        return
    with system_verbindung() as verbindung:
        migration.spiele_ein(verbindung)
    if demo_anmeldung():
        demo.richte_ein()


def stoppe() -> None:
    schliesse_becken()
