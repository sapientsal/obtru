"""Der Tresor: verschlüsselt, was nie lesbar in der Datenbank stehen darf.

Zum Beispiel die Zugangsmarken für ein verbundenes Postfach. Der Schlüssel
steht nur in der Umgebung des Servers (OBTRU_TRESOR_SCHLUESSEL), nie im Repo
und nie in der Datenbank. Ohne ihn lässt sich nichts öffnen.
"""

import os

from cryptography.fernet import Fernet, InvalidToken


class TresorFehler(Exception):
    """Der Tresor ist nicht eingerichtet, oder etwas ließ sich nicht öffnen."""


def _schloss() -> Fernet:
    schluessel = os.environ.get("OBTRU_TRESOR_SCHLUESSEL", "").strip()
    if not schluessel:
        raise TresorFehler("OBTRU_TRESOR_SCHLUESSEL fehlt")
    try:
        return Fernet(schluessel.encode())
    except ValueError as fehler:
        raise TresorFehler("OBTRU_TRESOR_SCHLUESSEL hat nicht die richtige Form") from fehler


def bereit() -> bool:
    try:
        _schloss()
    except TresorFehler:
        return False
    return True


def neuer_schluessel() -> str:
    """Erzeugt einen Schlüssel für die Umgebung des Servers."""
    return Fernet.generate_key().decode()


def verschliesse(text: str) -> str:
    return _schloss().encrypt(text.encode()).decode()


def oeffne(verschlossen: str, hoechstens_sekunden: int | None = None) -> str:
    """Öffnet etwas Verschlossenes. Mit hoechstens_sekunden nur, wenn es nicht älter ist."""
    try:
        return _schloss().decrypt(verschlossen.encode(), ttl=hoechstens_sekunden).decode()
    except InvalidToken as fehler:
        raise TresorFehler("Das ließ sich nicht öffnen: falscher Schlüssel, verändert oder zu alt") from fehler
