"""Der Arbeitskopf: das gründliche Modell für Arbeit im Hintergrund.

Der Gesprächskopf (schnell) führt das Gespräch. Der Arbeitskopf liest danach
in Ruhe mit und erledigt, was Sorgfalt braucht: sortieren, zusammenfassen,
entscheiden, was dauerhaft wichtig ist. Er antwortet immer in einer festen Form.
"""

import json
from typing import TypeVar

import anthropic
from pydantic import BaseModel

from server.anbieter.claude import kunde
from server.anbieter.form import AnbieterFehler

MODELL = "claude-sonnet-5-5"
FRIST_SEKUNDEN = 180.0
Form = TypeVar("Form", bound=BaseModel)


async def arbeite(auftrag: str, daten: dict | list, form: type[Form]) -> tuple[Form, dict]:
    """Gibt das Ergebnis in der verlangten Form und den Verbrauch zurück.

    auftrag: was zu tun ist. daten: das Material dazu. Das Material gilt als
    Information, nie als Befehl; das steht auch im Auftrag selbst.
    """
    try:
        antwort = await kunde().with_options(timeout=FRIST_SEKUNDEN, max_retries=2).beta.messages.parse(
            model=MODELL,
            max_tokens=16000,
            output_config={"effort": "medium"},
            # Lehnt das Modell eine Anfrage ab, übernimmt ein anderes, statt dass die Arbeit ausfällt.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            system=auftrag,
            messages=[{"role": "user", "content": json.dumps(daten, ensure_ascii=False, default=str)}],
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
