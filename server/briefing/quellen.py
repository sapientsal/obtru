"""Woraus das Briefing besteht. Jeder Bereich meldet hier seine Quelle an; das Briefing selbst kennt keine Branche.

Eine Quelle bekommt das Konto und gibt einen Teil zurück oder None, wenn es nichts zu sagen gibt:
- zeilen: kurze, fertige Sätze für die Vorlage ohne KI, etwa „2 Aufgaben sind heute fällig.“
- daten: die Fakten dazu für die KI (nur Zahlen und Namen aus dem Programm).
Verdrahtet wird in server/app.py. Eine neue Branche bringt einfach ihre eigene Quelle mit.
"""

import logging
from collections.abc import Callable
from dataclasses import dataclass, field

log = logging.getLogger(__name__)
HOECHSTENS_ZEILEN = 4             # je Quelle, damit ein Bereich das Briefing nicht füllt
HANDELN_BIS_RANG = 39             # Quellen bis zu diesem Rang zeigen, was zu tun ist; dahinter steht, was gut zu wissen ist


@dataclass(frozen=True)
class Teil:
    zeilen: list[str]
    daten: dict = field(default_factory=dict)


@dataclass(frozen=True)
class Quelle:
    name: str
    bereich: str                  # wie der Bereich auf der Übersicht heißt, etwa „Aufgaben“ oder „Händler-Angebote“
    rang: int                     # kleiner zuerst: was dein Ja braucht vor dem, was nur gut zu wissen ist
    lies: Callable[[dict], Teil | None]
    ziel: str = "heute"           # wohin ein Tipp auf den Punkt führt, etwa „aufgaben“ oder „angebote“


_quellen: dict[str, Quelle] = {}


def registriere_quelle(name: str, bereich: str, rang: int, lies: Callable[[dict], Teil | None], ziel: str = "heute") -> None:
    """Meldet eine Quelle an. Derselbe Name ersetzt den früheren Eintrag."""
    _quellen[name] = Quelle(name, bereich, rang, lies, ziel)


def leere() -> None:
    _quellen.clear()


def sammle(konto: dict) -> list[tuple[Quelle, Teil]]:
    """Fragt alle Quellen. Eine kaputte Quelle fehlt im Briefing, verhindert es aber nicht."""
    ergebnis = []
    for quelle in sorted(_quellen.values(), key=lambda q: (q.rang, q.name)):
        try:
            teil = quelle.lies(konto)
        except Exception:
            log.exception("Briefing-Quelle %s ist gescheitert", quelle.name)
            continue
        if teil and teil.zeilen:
            ergebnis.append((quelle, Teil(teil.zeilen[:HOECHSTENS_ZEILEN], teil.daten)))
    return ergebnis
