"""Welche Hintergrundläufe es gibt. Module melden ihre Läufe hier an."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Auftrag:
    art: str
    ab_stunde: int                                   # ab dieser Stunde (deutsche Zeit) ist der Lauf täglich fällig
    ablauf: Callable[[dict], Awaitable[object]]      # bekommt das Konto


_auftraege: dict[str, Auftrag] = {}


def registriere(art: str, ab_stunde: int, ablauf: Callable[[dict], Awaitable[object]]) -> None:
    """Meldet einen täglichen Lauf an. Derselbe Name ersetzt den früheren Eintrag."""
    if not 0 <= ab_stunde <= 23:
        raise ValueError("ab_stunde muss zwischen 0 und 23 liegen")
    _auftraege[art] = Auftrag(art, ab_stunde, ablauf)


def alle() -> list[Auftrag]:
    return list(_auftraege.values())


def leere() -> None:
    _auftraege.clear()
