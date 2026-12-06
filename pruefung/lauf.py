"""Das Prüfprogramm. Aufruf: python -m pruefung.lauf

Endet mit Fehler, sobald eine Regel aus REGELN.md verletzt ist.
"""

import sys
from pathlib import Path

from pruefung import dateilaenge, firmenkennung, modulgrenzen, tests_vorhanden
from pruefung.befund import FEHLER, Befund, lade_ausnahmen


def pruefe_alles(wurzel: Path) -> list[Befund]:
    ausnahmen, befunde = lade_ausnahmen(wurzel)
    befunde += dateilaenge.pruefe(wurzel, ausnahmen["dateilaenge"])
    befunde += modulgrenzen.pruefe(wurzel)
    befunde += firmenkennung.pruefe(wurzel, ausnahmen["tabelle"])
    befunde += tests_vorhanden.pruefe(wurzel)
    return befunde


def haupt(wurzel: Path | None = None) -> int:
    wurzel = wurzel or Path(__file__).resolve().parent.parent
    befunde = pruefe_alles(wurzel)
    for befund in befunde:
        print(befund.zeile())
    fehler = sum(befund.schwere == FEHLER for befund in befunde)
    if fehler:
        print(f"\nAbgelehnt: {fehler} Regelverstoß/-verstöße. Siehe REGELN.md.")
        return 1
    print("Prüfung bestanden.")
    return 0


if __name__ == "__main__":
    sys.exit(haupt())
