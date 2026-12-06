"""Ein nachgestelltes Modell für den durchgehenden Lauf: spielt feste Züge ab und findet die Nummern der Stellen in der Ansicht."""

import re

VERBRAUCH = {"modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 2000, "ausgabe": 80, "cache_gelesen": 0, "cache_geschrieben": 0}


def ansichten(verlauf: list[dict]) -> list[str]:
    """Alle Texte im Verlauf, die eine volle Ansicht sind."""
    texte = []
    for beitrag in verlauf:
        for block in beitrag["content"] if beitrag["role"] == "user" else []:
            for teil in [block] + (block.get("content", []) if block.get("type") == "tool_result" else []):
                if teil.get("type") == "text" and "ANSICHT (" in teil["text"]:
                    texte.append(teil["text"])
    return texte


def nummer(verlauf: list[dict], stelle: str) -> int:
    treffer = re.search(r"^(\d+) \w+ „" + re.escape(stelle), ansichten(verlauf)[-1], re.M)
    return int(treffer.group(1)) if treffer else 999


def kopf(zuege: list, gesehen: list | None = None):
    """zuege: je Runde eine Liste von (Handgriff, Eingabe) oder ein Text. Eine Stelle wird mit ihrem Text genannt."""
    offen = list(zuege)

    async def runde(auftrag, werkzeuge, verlauf, muehe="medium", letzte=False):
        if gesehen is not None:
            gesehen.append({"verlauf": verlauf, "letzte": letzte, "werkzeuge": [w["name"] for w in werkzeuge]})
        zug = offen.pop(0) if offen else "Mehr weiß ich nicht."
        if letzte or isinstance(zug, str):
            text = zug if isinstance(zug, str) else "Schluss."
            return [{"type": "text", "text": text}], [], text, dict(VERBRAUCH)
        aufrufe = []
        for nr, (name, eingabe) in enumerate(zug):
            eingabe = dict(eingabe)
            if isinstance(eingabe.get("stelle"), str):
                eingabe["stelle"] = nummer(verlauf, eingabe["stelle"])
            if name == "fuelle":
                eingabe["felder"] = [{"stelle": nummer(verlauf, f["stelle"]), "text": f["text"]} for f in eingabe["felder"]]
            aufrufe.append({"id": f"zug_{len(verlauf)}_{nr}", "name": name, "eingabe": eingabe})
        return [{"type": "tool_use", "id": a["id"], "name": a["name"], "input": a["eingabe"]} for a in aufrufe], aufrufe, "", dict(VERBRAUCH)

    return runde
