"""Welche Hintergrundläufe es gibt. Module melden ihre Läufe hier an."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Auftrag:
    art: str
    ab_stunde: int                                   # ab dieser Stunde (deutsche Zeit) ist der Lauf täglich fällig
    ablauf: Callable[[dict], Awaitable[object]]      # bekommt das Konto


@dataclass(frozen=True)
class Taktauftrag:
    art: str
    alle_minuten: int                                # so oft läuft er je Konto, den ganzen Tag über
    ablauf: Callable[[dict], Awaitable[object]]


_auftraege: dict[str, Auftrag] = {}
_taktauftraege: dict[str, Taktauftrag] = {}


def registriere(art: str, ab_stunde: int, ablauf: Callable[[dict], Awaitable[object]]) -> None:
    """Meldet einen täglichen Lauf an. Derselbe Name ersetzt den früheren Eintrag."""
    if not 0 <= ab_stunde <= 23:
        raise ValueError("ab_stunde muss zwischen 0 und 23 liegen")
    _auftraege[art] = Auftrag(art, ab_stunde, ablauf)


def registriere_takt(art: str, alle_minuten: int, ablauf: Callable[[dict], Awaitable[object]]) -> None:
    """Meldet einen Lauf an, der sich den Tag über wiederholt, zum Beispiel das Abrufen neuer Mails."""
    if alle_minuten < 1:
        raise ValueError("alle_minuten muss mindestens 1 sein")
    _taktauftraege[art] = Taktauftrag(art, alle_minuten, ablauf)


def alle() -> list[Auftrag]:
    return list(_auftraege.values())


def alle_im_takt() -> list[Taktauftrag]:
    return list(_taktauftraege.values())


def leere() -> None:
    _auftraege.clear()
    _taktauftraege.clear()
