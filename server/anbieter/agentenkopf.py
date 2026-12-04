"""Ein Kopf für lange Aufgaben mit Werkzeugen: eine Runde eines durchgehenden Gesprächs (Entscheidung 048).

Anders als der starke Kopf im Gespräch (werkzeugkopf.py), der in wenigen Runden antwortet, führt hier der Aufrufer die
Schleife selbst: Er hält den Verlauf, führt die Werkzeuge aus, kürzt Altes und entscheidet, wann Schluss ist. Diese
Datei macht genau eine Runde: Verlauf hin, Antwort mit Werkzeug-Aufrufen zurück. Was das Modell vom Verlauf schon
kennt, liest der Anbieter aus seinem Zwischenspeicher; dafür setzt runde() die Marke ans Ende des letzten eigenen
Beitrags, denn bis dorthin ändert der Aufrufer nichts mehr.
"""

import anthropic

from server.anbieter.claude import kunde
from server.anbieter.form import AnbieterFehler

MODELL = "claude-sonnet-5-5"
FRIST_SEKUNDEN = 90.0
MAX_AUSGABE = 2000
MERKEN = {"type": "ephemeral"}


def _mit_marke(verlauf: list[dict]) -> list[dict]:
    """Der Verlauf mit der Marke für den Zwischenspeicher am letzten Beitrag des Modells. Das Original bleibt unberührt."""
    for stelle in range(len(verlauf) - 1, -1, -1):
        if verlauf[stelle]["role"] == "assistant" and verlauf[stelle]["content"]:
            inhalt = list(verlauf[stelle]["content"])
            inhalt[-1] = {**inhalt[-1], "cache_control": MERKEN}
            return [*verlauf[:stelle], {"role": "assistant", "content": inhalt}, *verlauf[stelle + 1:]]
    return verlauf


async def runde(auftrag: str, werkzeuge: list[dict], verlauf: list[dict], muehe: str = "medium", letzte: bool = False) -> tuple[list[dict], list[dict], str, dict]:
    """Eine Runde: (Beitrag des Modells für den Verlauf, Aufrufe [{id, name, eingabe}], sein Text, Verbrauch).

    verlauf endet mit einem Beitrag des Aufrufers (Aufgabe oder Werkzeug-Ergebnisse). Mit letzte gibt es keine Werkzeuge
    mehr: Das Modell muss mit dem antworten, was es hat. Gedanken des Modells gehen nicht in den Verlauf zurück, damit
    der Aufrufer Altes kürzen darf; was es behalten will, schreibt es in seine Aufrufe."""
    try:
        antwort = await kunde().with_options(timeout=FRIST_SEKUNDEN, max_retries=2).messages.create(
            model=MODELL, max_tokens=MAX_AUSGABE, output_config={"effort": muehe},
            system=[{"type": "text", "text": auftrag, "cache_control": MERKEN}],
            tools=werkzeuge, tool_choice={"type": "none"} if letzte else {"type": "auto"}, messages=_mit_marke(verlauf))
    except anthropic.APIError as fehler:
        raise AnbieterFehler(f"Agentenkopf: {fehler}") from fehler
    if antwort.stop_reason == "refusal":
        raise AnbieterFehler("Agentenkopf: Das Modell hat die Aufgabe abgelehnt")
    usage = antwort.usage
    verbrauch = {"modell": MODELL, "geschaetzt": False, "eingabe": usage.input_tokens or 0, "ausgabe": usage.output_tokens or 0,
                 "cache_gelesen": getattr(usage, "cache_read_input_tokens", 0) or 0,
                 "cache_geschrieben": getattr(usage, "cache_creation_input_tokens", 0) or 0}
    beitrag, aufrufe, texte = [], [], []
    for block in antwort.content:
        if block.type == "text" and block.text.strip():
            beitrag.append({"type": "text", "text": block.text})
            texte.append(block.text.strip())
        elif block.type == "tool_use":
            beitrag.append({"type": "tool_use", "id": block.id, "name": block.name, "input": block.input})
            aufrufe.append({"id": block.id, "name": block.name, "eingabe": dict(block.input or {})})
    return beitrag, aufrufe, " ".join(texte), verbrauch
