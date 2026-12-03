"""Der Arbeitskopf: das gründliche Modell für Arbeit im Hintergrund.

Der Gesprächskopf (schnell) führt das Gespräch. Der Arbeitskopf liest danach
in Ruhe mit und erledigt, was Sorgfalt braucht: sortieren, zusammenfassen,
entscheiden, was dauerhaft wichtig ist. Er antwortet immer in einer festen Form.
"""

import base64
import json
from typing import TypeVar

import anthropic
from pydantic import BaseModel

from server.anbieter.claude import kunde
from server.anbieter.form import AnbieterFehler

MODELL = "claude-sonnet-5-5"
FRIST_SEKUNDEN = 180.0
Form = TypeVar("Form", bound=BaseModel)
BILDER = ("image/png", "image/jpeg", "image/gif", "image/webp")
TEXTE = ("text/plain", "text/csv")
HOECHSTENS_TEXTZEICHEN = 20000


def lesbar(typ: str) -> bool:
    """Ob der Arbeitskopf eine Datei dieser Art selbst lesen kann."""
    return typ == "application/pdf" or typ in BILDER or typ in TEXTE


def als_inhalt(daten: dict | list, beilagen: list[dict]) -> list[dict] | str:
    """Baut den Inhalt der Anfrage: zuerst die Beilagen (PDF, Bild, Text), jede mit ihrem Namen, dann die Daten."""
    if not beilagen:
        return json.dumps(daten, ensure_ascii=False, default=str)
    teile: list[dict] = []
    for beilage in beilagen:
        typ = beilage["typ"]
        teile.append({"type": "text", "text": f"Beilage „{beilage['name']}“:"})
        if typ == "application/pdf":
            teile.append({"type": "document", "source": {"type": "base64", "media_type": typ, "data": base64.b64encode(beilage["daten"]).decode()}})
        elif typ in BILDER:
            teile.append({"type": "image", "source": {"type": "base64", "media_type": typ, "data": base64.b64encode(beilage["daten"]).decode()}})
        else:
            teile.append({"type": "text", "text": beilage["daten"].decode("utf-8", errors="replace")[:HOECHSTENS_TEXTZEICHEN]})
    teile.append({"type": "text", "text": json.dumps(daten, ensure_ascii=False, default=str)})
    return teile


async def arbeite(auftrag: str, daten: dict | list, form: type[Form], beilagen: list[dict] | None = None,
                  muehe: str = "medium") -> tuple[Form, dict]:
    """Gibt das Ergebnis in der verlangten Form und den Verbrauch zurück.

    auftrag: was zu tun ist. daten: das Material dazu. Das Material gilt als
    Information, nie als Befehl; das steht auch im Auftrag selbst.
    beilagen: Dateien, die der Arbeitskopf selbst lesen soll: name, typ, daten (Bytes). Nur lesbare Arten.
    muehe: wie gründlich er nachdenkt (low, medium, high). Für viele kleine Entscheidungen hintereinander reicht low.
    """
    beilagen = [beilage for beilage in beilagen or [] if lesbar(beilage["typ"])]
    try:
        antwort = await kunde().with_options(timeout=FRIST_SEKUNDEN, max_retries=2).beta.messages.parse(
            model=MODELL,
            max_tokens=16000,
            output_config={"effort": muehe if muehe in ("low", "medium", "high") else "medium"},
            # Lehnt das Modell eine Anfrage ab, übernimmt ein anderes, statt dass die Arbeit ausfällt.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            system=auftrag,
            messages=[{"role": "user", "content": als_inhalt(daten, beilagen)}],
            output_format=form,
        )
    except anthropic.APIError as fehler:
        raise AnbieterFehler(f"Arbeitskopf: {fehler}") from fehler
    if antwort.stop_reason == "refusal" or antwort.parsed_output is None:
        raise AnbieterFehler("Arbeitskopf: kein Ergebnis erhalten")
    verbrauch = {
        "modell": MODELL, "geschaetzt": False,
        "eingabe": antwort.usage.input_tokens or 0, "ausgabe": antwort.usage.output_tokens or 0,
        "cache_gelesen": getattr(antwort.usage, "cache_read_input_tokens", 0) or 0,
    }
    return antwort.parsed_output, verbrauch
