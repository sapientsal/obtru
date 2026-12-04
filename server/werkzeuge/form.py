"""Die feste Form jedes Werkzeugs: Name, was es kann, Art, Freigabe.

Arten:
  lesen       holt nur Informationen
  entwerfen   bereitet etwas vor, das bei Obtru bleibt
  ausfuehren  ändert etwas außerhalb von Obtru (senden, buchen, eintragen)

Was ausführt, braucht immer eine Freigabe. Das steht hier im Programm und
lässt sich von keiner Anweisung an die KI umgehen.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass
from uuid import UUID

ARTEN = ("lesen", "entwerfen", "ausfuehren")
NAMENSFORM = re.compile(r"[a-z][a-z0-9_]{2,40}")


@dataclass(frozen=True)
class Kontext:
    """Für wen das Werkzeug gerade arbeitet."""

    firma_id: UUID
    konto_id: UUID


@dataclass(frozen=True)
class Werkzeug:
    name: str
    beschreibung: str
    art: str
    braucht_freigabe: bool
    ausfuehren: Callable[[Kontext, dict], dict]
    # Ein Satz für den Menschen, der freigibt: Was genau soll passieren?
    titel: Callable[[dict], str]

    def __post_init__(self) -> None:
        if not NAMENSFORM.fullmatch(self.name):
            raise ValueError(f"Werkzeugname '{self.name}': nur Kleinbuchstaben, Ziffern und _")
        if not self.beschreibung.strip():
            raise ValueError(f"Werkzeug '{self.name}' braucht eine Beschreibung")
        if self.art not in ARTEN:
            raise ValueError(f"Werkzeug '{self.name}': Art muss eine von {ARTEN} sein")
        if self.art == "ausfuehren" and not self.braucht_freigabe:
            raise ValueError(f"Werkzeug '{self.name}' führt aus und braucht deshalb eine Freigabe")
