"""Was die Bereiche live zu einem Namen wissen, etwa die Händler-Angebote: Suchprofil, letzte Antwort.

Die Karte kennt keine Branche. Ein Bereich meldet in server/app.py eine Quelle an. Sie bekommt das Konto
und einen Namen und gibt kurze Sätze zurück (oder nichts). Diese Sätze werden nicht gespeichert, sie
sind immer frisch aus dem Bereich.
"""

import logging
from collections.abc import Callable
from dataclasses import dataclass

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Quelle:
    name: str                                       # wie der Bereich heißt, etwa „Händler-Angebote“
    lies: Callable[[dict, str], list[str]]
    namen: Callable[[dict], list[dict]] | None      # optional: alle Namen, die der Bereich kennt ({name, rolle, emails})


_quellen: dict[str, Quelle] = {}


def registriere(name: str, lies: Callable[[dict, str], list[str]], namen: Callable[[dict], list[dict]] | None = None) -> None:
    _quellen[name] = Quelle(name, lies, namen)


def leere() -> None:
    _quellen.clear()


def zu(konto: dict, name: str) -> dict[str, list[str]]:
    """Je Bereich, was er zu diesem Namen weiß. Eine kaputte Quelle fehlt, stört aber nicht."""
    ergebnis = {}
    for quelle in _quellen.values():
        try:
            saetze = [s for s in quelle.lies(konto, name) if s][:6]
        except Exception:
            log.exception("Kartenquelle %s ist gescheitert", quelle.name)
            continue
        if saetze:
            ergebnis[quelle.name] = saetze
    return ergebnis


def bekannte_namen(konto: dict) -> list[dict]:
    """Alle Namen, die die Bereiche kennen, für das Verzeichnis im Gespräch."""
    alle = []
    for quelle in _quellen.values():
        if quelle.namen is None:
            continue
        try:
            alle += [{**n, "bereich": quelle.name} for n in quelle.namen(konto)]
        except Exception:
            log.exception("Kartenquelle %s ist gescheitert", quelle.name)
    return alle
