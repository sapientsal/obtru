"""Das Verzeichnis aller Werkzeuge.

Jeder Unterordner von server/werkzeuge mit einer tuer.py, die WERKZEUG
bereitstellt, wird beim Start gefunden. Ordner mit _ am Anfang (die Vorlage)
nur, wenn es ausdrücklich gewünscht ist.
"""

import importlib
from pathlib import Path

from server.werkzeuge.form import Werkzeug

ORDNER = Path(__file__).resolve().parent
_werkzeuge: dict[str, Werkzeug] = {}


def melde_an(werkzeug: Werkzeug) -> None:
    if werkzeug.name in _werkzeuge and _werkzeuge[werkzeug.name] is not werkzeug:
        raise ValueError(f"Werkzeug '{werkzeug.name}' gibt es schon")
    _werkzeuge[werkzeug.name] = werkzeug


def lade_alle(mit_vorlage: bool = False) -> None:
    _werkzeuge.clear()
    for tuer in sorted(ORDNER.glob("*/tuer.py")):
        ordner = tuer.parent.name
        if ordner.startswith("_") and not mit_vorlage:
            continue
        modul = importlib.import_module(f"server.werkzeuge.{ordner}.tuer")
        melde_an(modul.WERKZEUG)


def hole(name: str) -> Werkzeug | None:
    return _werkzeuge.get(name)


def alle() -> list[Werkzeug]:
    return sorted(_werkzeuge.values(), key=lambda werkzeug: werkzeug.name)
