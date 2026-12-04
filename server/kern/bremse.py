"""Bremse gegen Passwort-Raten: nach zu vielen Fehlversuchen ist kurz Pause."""

import time

MAX_FEHLVERSUCHE = 5
FENSTER_SEKUNDEN = 15 * 60


class Bremse:
    def __init__(self, maximal: int = MAX_FEHLVERSUCHE, fenster: float = FENSTER_SEKUNDEN):
        self.maximal = maximal
        self.fenster = fenster
        self._versuche: dict[str, list[float]] = {}

    def _frisch(self, wer: str, jetzt: float) -> list[float]:
        frisch = [zeit for zeit in self._versuche.get(wer, []) if jetzt - zeit < self.fenster]
        if frisch:
            self._versuche[wer] = frisch
        else:
            self._versuche.pop(wer, None)
        return frisch

    def gesperrt(self, wer: str, jetzt: float | None = None) -> bool:
        return len(self._frisch(wer, jetzt or time.monotonic())) >= self.maximal

    def fehlversuch(self, wer: str, jetzt: float | None = None) -> None:
        jetzt = jetzt or time.monotonic()
        self._versuche[wer] = self._frisch(wer, jetzt) + [jetzt]

    def erfolg(self, wer: str) -> None:
        self._versuche.pop(wer, None)

    def leere(self) -> None:
        self._versuche.clear()


anmelde_bremse = Bremse()
