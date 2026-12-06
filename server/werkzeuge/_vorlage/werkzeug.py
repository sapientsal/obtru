"""Vorlage für ein Werkzeug. Sie tut nichts Echtes: Sie gibt den Text zurück.

In der Test-Umgebung ist sie eingeschaltet, damit sich der Weg über die
Freigabe ausprobieren lässt.
"""

from server.werkzeuge.tuer import Kontext, Werkzeug

MAX_ZEICHEN = 500


def titel(eingabe: dict) -> str:
    return f"Probe-Nachricht: „{str(eingabe.get('text', ''))[:80]}“"


def ausfuehren(kontext: Kontext, eingabe: dict) -> dict:
    text = str(eingabe.get("text", "")).strip()
    if not text:
        raise ValueError("Der Text fehlt")
    if len(text) > MAX_ZEICHEN:
        raise ValueError(f"Der Text ist länger als {MAX_ZEICHEN} Zeichen")
    return {"gesendet": text}


WERKZEUG = Werkzeug(
    name="vorlage",
    beschreibung="Probe-Werkzeug: tut so, als würde es eine Nachricht senden.",
    art="ausfuehren",
    braucht_freigabe=True,
    ausfuehren=ausfuehren,
    titel=titel,
)
