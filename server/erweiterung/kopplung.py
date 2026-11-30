"""Koppeln ohne Abtippen: Die angemeldete App holt einen Code und reicht ihn an die Erweiterung (Entscheidung 043).

Der Code gilt zwei Minuten und nur einmal. Er liegt nur im Speicher dieses Servers, als Prüfsumme.
"""

import time

from server.kern.tuer import neuer_schluessel, schluessel_hash

GILT_SEKUNDEN = 120
_codes: dict[str, tuple[dict, float]] = {}


def neuer_code(konto: dict, jetzt: float | None = None) -> str:
    jetzt = jetzt or time.monotonic()
    for alt in [k for k, (_, bis) in _codes.items() if bis < jetzt]:
        _codes.pop(alt, None)
    code = neuer_schluessel()
    _codes[schluessel_hash(code)] = ({"id": konto["id"], "firma_id": konto["firma_id"]}, jetzt + GILT_SEKUNDEN)
    return code


def loese_ein(code: str, jetzt: float | None = None) -> dict | None:
    """Gibt das Konto zum Code zurück und verbraucht ihn. None, wenn er falsch, schon benutzt oder abgelaufen ist."""
    gefunden = _codes.pop(schluessel_hash(code), None)
    if gefunden is None or gefunden[1] < (jetzt or time.monotonic()):
        return None
    return gefunden[0]
