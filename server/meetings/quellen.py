"""Meeting-Quellen: die Wege, auf denen ein Meeting zu Obtru kommt.

Jede Quelle liefert am Ende dasselbe, eine Mitschrift mit Sprechern. Danach
laufen Sortierung und Freigabe für alle gleich. Eine Quelle gehört zu einem
Adapter aus den Anbindungen und lässt sich je Firma ein- und ausschalten.

bauart "ton_vom_geraet": Der Browser schickt den Ton, der Server schreibt
mit (mithoeren.py). Eine spätere Quelle, bei der ein fremder Dienst dem
Meeting beitritt, bekommt eine eigene Bauart und liefert ihre Mitschrift
über dieselbe Ablage ab.
"""

from dataclasses import dataclass
from uuid import UUID

from server.anbindungen import tuer as anbindungen


@dataclass(frozen=True)
class Quelle:
    id: str
    adapter: str          # Kennung in den Anbindungen
    art: str              # wie das Meeting gespeichert wird
    bauart: str


QUELLEN = (
    Quelle("vor_ort", "meeting_vor_ort", "vor_ort", "ton_vom_geraet"),
    Quelle("rechner", "meeting_rechner_ton", "online", "ton_vom_geraet"),
)
NACH_ID = {quelle.id: quelle for quelle in QUELLEN}


def erlaubte(firma_id: UUID) -> list[str]:
    """Die Quellen, die diese Firma eingeschaltet hat."""
    an = set(anbindungen.eingeschaltete(firma_id, "meeting"))
    return [quelle.id for quelle in QUELLEN if quelle.adapter in an]


def waehle(firma_id: UUID, kennung: str) -> Quelle | None:
    """Die Quelle zu einer Kennung, wenn es sie gibt und die Firma sie eingeschaltet hat."""
    quelle = NACH_ID.get(kennung)
    return quelle if quelle is not None and anbindungen.ist_an(firma_id, quelle.adapter) else None
