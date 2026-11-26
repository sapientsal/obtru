"""Die feste Form der Anbieter: Zuhören, Denken, Sprechen.

Jeder Anbieter hängt hinter einer dieser drei Formen und ist dadurch
austauschbar. Der Sprach-Dienst kennt nur diese Formen, nie den Anbieter.
"""

from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Protocol

ABTASTRATE_MIKROFON = 16000

# Arten von Zuhör-Ereignissen
BEGINN = "beginn"        # der Mensch fängt an zu sprechen
ZWISCHEN = "zwischen"    # Zwischenstand des erkannten Textes
FAST_ENDE = "fast_ende"  # wahrscheinlich fertig: Antwort schon vorbereiten
WEITER = "weiter"        # doch nicht fertig, der Mensch spricht weiter
ENDE = "ende"            # der Mensch ist fertig


@dataclass(frozen=True)
class Zuhoerereignis:
    art: str
    text: str = ""


class Zuhoerer(Protocol):
    """Wandelt Sprache laufend in Text um und erkennt, wann jemand fertig ist."""

    async def verbinde(self) -> None: ...
    async def sende(self, ton: bytes) -> None: ...
    def ereignisse(self) -> AsyncIterator[Zuhoerereignis]: ...
    async def schliesse(self) -> None: ...


class Denker(Protocol):
    """Das Textmodell. Liefert die Antwort stückweise."""

    name: str

    def antworte(self, anweisung: str, verlauf: list[dict]) -> AsyncIterator[str]: ...
    async def waerme(self) -> None:
        """Hält die Verbindung zum Anbieter offen, damit die Antwort ohne Aufbau startet."""


class Sprecher(Protocol):
    """Die Stimme. Liefert Ton als rohe 16-Bit-Werte, ein Kanal."""

    name: str
    abtastrate: int

    def sprich(self, stuecke: AsyncIterator[str]) -> AsyncIterator[bytes]:
        """Nimmt den Text, während er entsteht, und liefert den Ton, während er entsteht."""


class AnbieterFehler(Exception):
    """Ein Anbieter ist nicht erreichbar oder nicht eingerichtet."""
