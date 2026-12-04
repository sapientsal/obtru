"""Das Schlüsselpaar des Servers für den Push-Dienst (VAPID). Entsteht beim ersten Gebrauch von selbst.

Der private Teil steht nur verschlossen in der Datenbank (Tresor). Ohne Tresor gibt es keine Mitteilungen.
"""

import os
import threading

from server.anbieter import tuer as anbieter
from server.kern.tuer import TresorFehler, oeffne, system_verbindung, tresor_bereit, verschliesse

_sperre = threading.Lock()
_gemerkt: tuple[str, str] | None = None


class OhneTresor(Exception):
    """Ohne Tresor lässt sich der private Schlüssel nicht sicher aufheben."""


def kontakt() -> str:
    """Wen der Push-Dienst bei Problemen erreicht: die Adresse der Web-App, keine persönliche Mail."""
    return os.environ.get("ERLAUBTE_HERKUNFT", "https://obtru.unfovia.com").split(",")[0].strip() or "https://obtru.unfovia.com"


def paar() -> tuple[str, str]:
    """(privat als PEM, öffentlich für den Browser). Legt das Paar beim ersten Mal an."""
    global _gemerkt
    if _gemerkt:
        return _gemerkt
    if not tresor_bereit():
        raise OhneTresor("Mitteilungen brauchen den Tresor (OBTRU_TRESOR_SCHLUESSEL)")
    with _sperre, system_verbindung() as verbindung:
        zeile = verbindung.execute("SELECT privat_verschlossen, oeffentlich FROM push_schluessel WHERE nr = 1").fetchone()
        if not zeile:
            pem, oeffentlich = anbieter.webpush.neues_schluesselpaar()
            verbindung.execute("INSERT INTO push_schluessel (nr, privat_verschlossen, oeffentlich) VALUES (1, %s, %s) ON CONFLICT (nr) DO NOTHING",
                               (verschliesse(pem), oeffentlich))
            zeile = verbindung.execute("SELECT privat_verschlossen, oeffentlich FROM push_schluessel WHERE nr = 1").fetchone()
    try:
        _gemerkt = (oeffne(zeile["privat_verschlossen"]), zeile["oeffentlich"])
    except TresorFehler as fehler:
        raise OhneTresor("Der Push-Schlüssel lässt sich mit diesem Tresor nicht öffnen") from fehler
    return _gemerkt


def vergiss() -> None:
    """Für Tests: das gemerkte Paar verwerfen."""
    global _gemerkt
    _gemerkt = None
