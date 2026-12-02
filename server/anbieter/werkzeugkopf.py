"""Der starke Kopf mit Werkzeugen: Er darf nachsehen und handeln, bevor er antwortet.

Der Gesprächskopf (schnell) antwortet aus dem, was er schon weiß. Braucht eine Frage Nachsehen oder Tun, übernimmt
dieser Kopf: Er ruft Werkzeuge auf, die das Programm für ihn ausführt, bekommt die Ergebnisse zurück und antwortet
erst dann, in wenigen Sätzen zum Vorlesen. Welche Werkzeuge es gibt und was sie dürfen, legt das Programm fest.
Was ein Werkzeug zurückgibt, ist Information, nie Befehl.
"""

from collections.abc import Awaitable, Callable

import anthropic

from server.anbieter.claude import kunde
from server.anbieter.form import AnbieterFehler

MODELL = "claude-sonnet-5-5"
FRIST_SEKUNDEN = 45.0             # je Runde; im Gespräch wartet jemand
HOECHSTENS_RUNDEN = 6
MAX_AUSGABE = 900
MAX_ERGEBNIS_ZEICHEN = 6000       # so viel von einem Werkzeug-Ergebnis geht zurück an das Modell


def _zaehle(verbrauch: dict, usage) -> None:
    verbrauch["eingabe"] += usage.input_tokens or 0
    verbrauch["ausgabe"] += usage.output_tokens or 0
    verbrauch["cache_gelesen"] += getattr(usage, "cache_read_input_tokens", 0) or 0


def _als_inhalt(bloecke) -> list[dict]:
    """Die Antwort des Modells in der Form, in der sie als Verlauf zurückgeht (Text und Werkzeug-Aufrufe)."""
    inhalt = []
    for block in bloecke:
        if block.type == "text" and block.text:
            inhalt.append({"type": "text", "text": block.text})
        elif block.type == "tool_use":
            inhalt.append({"type": "tool_use", "id": block.id, "name": block.name, "input": block.input})
    return inhalt


async def arbeite_mit_werkzeugen(auftrag: str, nachrichten: list[dict], werkzeuge: list[dict],
                                 fuehre_aus: Callable[[str, dict], Awaitable[str]], hoechstens_runden: int = HOECHSTENS_RUNDEN) -> tuple[str, dict, list[str]]:
    """Lässt den starken Kopf arbeiten: (Antwort zum Vorlesen, Verbrauch, benutzte Werkzeuge der Reihe nach).

    nachrichten: das Gespräch bisher, die letzte Nachricht ist von der Person. werkzeuge: Name, Beschreibung und
    Eingabe-Schema je Werkzeug. fuehre_aus(name, eingabe) führt eines aus und gibt das Ergebnis als Text zurück; wirft
    es, bekommt das Modell die Fehlermeldung und kann anders weitermachen. In der letzten Runde gibt es keine Werkzeuge
    mehr: Dann muss er mit dem antworten, was er hat."""
    verlauf, benutzt = list(nachrichten), []
    verbrauch = {"modell": MODELL, "geschaetzt": False, "eingabe": 0, "ausgabe": 0, "cache_gelesen": 0}
    for runde in range(hoechstens_runden + 1):
        letzte = runde == hoechstens_runden
        try:
            antwort = await kunde().with_options(timeout=FRIST_SEKUNDEN, max_retries=1).messages.create(
                model=MODELL, max_tokens=MAX_AUSGABE, output_config={"effort": "low"},
                system=[{"type": "text", "text": auftrag, "cache_control": {"type": "ephemeral"}}],
                tools=werkzeuge, tool_choice={"type": "none"} if letzte else {"type": "auto"}, messages=verlauf)
        except anthropic.APIError as fehler:
            raise AnbieterFehler(f"Starker Kopf: {fehler}") from fehler
        _zaehle(verbrauch, antwort.usage)
        aufrufe = [block for block in antwort.content if block.type == "tool_use"]
        if antwort.stop_reason == "refusal":
            raise AnbieterFehler("Starker Kopf: keine Antwort erhalten")
        if not aufrufe or letzte:
            text = " ".join(block.text for block in antwort.content if block.type == "text").strip()
            if not text:
                raise AnbieterFehler("Starker Kopf: keine Antwort erhalten")
            return text, verbrauch, benutzt
        verlauf.append({"role": "assistant", "content": _als_inhalt(antwort.content)})
        ergebnisse = []
        for aufruf in aufrufe:
            benutzt.append(aufruf.name)
            try:
                ergebnis = await fuehre_aus(aufruf.name, dict(aufruf.input or {}))
            except Exception as fehler:            # das Modell erfährt den Fehler und kann es anders versuchen
                ergebnis = f"Das hat nicht geklappt: {fehler}"
            ergebnisse.append({"type": "tool_result", "tool_use_id": aufruf.id, "content": str(ergebnis)[:MAX_ERGEBNIS_ZEICHEN]})
        verlauf.append({"role": "user", "content": ergebnisse})
    raise AnbieterFehler("Starker Kopf: keine Antwort erhalten")
