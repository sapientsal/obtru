"""Zeitmessung für ein Gespräch: Wo bleibt die Zeit zwischen Frage und Antwort?

Alle Zeitpunkte sind Sekunden auf derselben Uhr. Die Antwortzeit ist die
Zeit vom Ende des Sprechens bis zum ersten Ton der Antwort.
"""

from dataclasses import dataclass
from statistics import median

ZIEL_SEKUNDEN = 1.0


@dataclass(frozen=True)
class Messung:
    sprechen_endet: float
    ende_erkannt: float | None = None
    erstes_wort: float | None = None
    erster_ton: float | None = None

    def _seit_ende(self, zeitpunkt: float | None) -> float | None:
        return None if zeitpunkt is None else round(zeitpunkt - self.sprechen_endet, 3)

    @property
    def antwortzeit(self) -> float | None:
        return self._seit_ende(self.erster_ton)

    def schritte(self) -> dict[str, float | None]:
        """Dauer je Schritt: Ende erkennen, Denken, Stimme."""

        def spanne(von: float | None, bis: float | None) -> float | None:
            return None if von is None or bis is None else round(bis - von, 3)

        return {
            "ende_erkennen": spanne(self.sprechen_endet, self.ende_erkannt),
            "denken": spanne(self.ende_erkannt, self.erstes_wort),
            "stimme": spanne(self.erstes_wort, self.erster_ton),
            "antwortzeit": self.antwortzeit,
        }


def auswertung(messungen: list[Messung], ziel: float = ZIEL_SEKUNDEN) -> dict:
    """Zusammenfassung über viele Fragen: Mitte, langsamste, Anteil im Ziel."""
    zeiten = sorted(m.antwortzeit for m in messungen if m.antwortzeit is not None)
    if not zeiten:
        return {"anzahl": len(messungen), "gemessen": 0, "mitte": None, "langsamste": None, "im_ziel": 0}
    return {
        "anzahl": len(messungen),
        "gemessen": len(zeiten),
        "mitte": round(median(zeiten), 3),
        "langsamste": zeiten[-1],
        "im_ziel": sum(zeit < ziel for zeit in zeiten),
    }
