"""Erkennt am Ton selbst, wann zuletzt gesprochen wurde.

Das ist die Stoppuhr für die Antwortzeit: unabhängig vom Anbieter, damit
alle Anbieter mit demselben Maß gemessen werden.
"""

from array import array
from math import sqrt

MINDESTPEGEL = 350.0
FAKTOR_UEBER_GRUNDRAUSCHEN = 3.0


def pegel(ton: bytes) -> float:
    """Mittlere Lautstärke eines Stücks Ton (16-Bit-Werte)."""
    werte = array("h")
    werte.frombytes(ton[: len(ton) - (len(ton) % 2)])
    if not werte:
        return 0.0
    return sqrt(sum(wert * wert for wert in werte) / len(werte))


class Sprechuhr:
    """Merkt sich den Zeitpunkt des letzten lauten Stücks."""

    def __init__(self) -> None:
        self.grundrauschen = 100.0
        self.zuletzt_gesprochen: float | None = None

    def hoere(self, ton: bytes, jetzt: float) -> bool:
        staerke = pegel(ton)
        laut = staerke > max(MINDESTPEGEL, self.grundrauschen * FAKTOR_UEBER_GRUNDRAUSCHEN)
        if laut:
            self.zuletzt_gesprochen = jetzt
        else:
            self.grundrauschen = 0.95 * self.grundrauschen + 0.05 * staerke
        return laut
