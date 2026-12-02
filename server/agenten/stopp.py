"""Agenten anhalten: per Knopf in der App oder im Gespräch („Ich halte die Agenten an.“).

Gestoppt wird im Programm, nicht von der KI: Die Aufgabe des Laufs wird abgebrochen. Läufe, die sanft anhalten
(lauf.sanft, etwa das Senden), hören nach dem aktuellen Schritt auf; der Rest bleibt liegen, bis die Person neu freigibt.
Jede Person kann nur ihre eigenen Läufe stoppen.
"""

import re
from collections.abc import Callable
from uuid import UUID

from server.agenten import plan
from server.agenten.lauf import AGENTEN, aktive
from server.kern.tuer import protokolliere

ANHALTEN = re.compile(r"^\W*ich halte (?:die agenten|alle agenten|den agenten|das senden|den versand) an\b", re.IGNORECASE)


def stoppe(konto: dict, lauf_id: UUID) -> bool:
    """Hält einen Lauf an. False, wenn er nicht (mehr) läuft oder einer anderen Person gehört."""
    gefunden = aktive.get(lauf_id)
    if gefunden is None or gefunden[0]["id"] != konto["id"] or gefunden[1].gestoppt:
        return False
    lauf = gefunden[1]
    lauf.gestoppt = True
    if not lauf.sanft and lauf.aufgabe is not None:
        lauf.aufgabe.cancel()
    protokolliere(konto["firma_id"], "agenten", "gestoppt", konto["id"], einzelheiten={"lauf": str(lauf_id)})
    return True


def laufende(konto: dict) -> list[UUID]:
    return [lauf_id for lauf_id, (wer, lauf) in list(aktive.items()) if wer["id"] == konto["id"] and not lauf.gestoppt]


def stoppe_alle(konto: dict) -> int:
    return sum(stoppe(konto, lauf_id) for lauf_id in laufende(konto))


def als_text(konto: dict) -> str:
    """Für das Wissen des Gesprächskopfs: Pläne und wie man die Agenten anhält."""
    teile = [plan.als_text(konto), "Agenten anhalten: Will die Person ausdrücklich, dass die Agenten aufhören (etwa „halt die Agenten an“, „hör auf zu "
             "senden“, „brich die Suche ab“), beginne deine Antwort genau mit „Ich halte die Agenten an.“ und sag sonst nichts. Frag "
             "dabei nicht nach, das Anhalten ist immer erlaubt. Ein bloßes „Stopp“ erledigt das Programm selbst; sagt die Person "
             "nur, dass du etwas lassen oder nicht tun sollst, hältst du keine Agenten an."]
    return "\n".join(t for t in teile if t)


def aus_gespraech(konto: dict, antwort: str, gesagt: list[str], sprich: Callable[[str], None], zeige: Callable[[dict], None]) -> bool:
    """„Ich halte die Agenten an.“ hält alle eigenen Läufe an; sonst geht es an die Pläne."""
    if not ANHALTEN.match(antwort):
        return plan.aus_gespraech(konto, antwort, gesagt, sprich, zeige)
    welche = [AGENTEN[aktive[i][1].agent][0] for i in laufende(konto) if i in aktive]
    zahl = stoppe_alle(konto)
    sprich(f"Angehalten: {', '.join(welche)}. Bei Mails gilt: Was schon draußen ist, bleibt draußen, der Rest geht zurück auf "
           "Entwurf. Sag das kurz." if zahl else "Es lief gerade kein Agent. Sag das kurz.")
    return True
