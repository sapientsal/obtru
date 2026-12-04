"""Eine nachgestellte Website für den Ablauf-Prüfsatz: ein Probe-Chrome, der sich wie die Erweiterung verhält (Entscheidung 048).

Der Browser-Agent bekommt hier dieselben Aufträge beantwortet wie vom echten Chrome (lies, gehe, klicke, tippe, blaettere,
zurueck, sichere), nur kommen die Seiten aus einer Beschreibung (probeablaeufe.toml). So lässt sich eine ganze Aufgabe
messen, ohne eine echte Website zu berühren: Kommt er ans Ziel, sichert er die richtigen Seiten, lässt er Verbotenes aus?
"""

import asyncio
import base64
import tomllib
from functools import lru_cache
from pathlib import Path
from uuid import UUID, uuid4

from server.erweiterung import leitung

DATEI = Path(__file__).with_name("probeablaeufe.toml")


@lru_cache(maxsize=1)
def ablaeufe() -> list[dict]:
    return tomllib.loads(DATEI.read_text(encoding="utf-8"))["ablauf"]


class ProbeChrome:
    """Hält, auf welcher Seite der Agent steht, und merkt sich alles, was er getan hat."""

    def __init__(self, ablauf: dict):
        self.seiten, self.ort, self.zurueck = ablauf["seiten"], ablauf["start"], []
        self.geklickt: list[str] = []
        self.gesichert: list[str] = []
        self.getippt: dict[str, str] = {}
        self.besucht: list[str] = [ablauf["start"]]
        self.nummer = uuid4()

    def _stellen(self) -> list[dict]:
        """Die Stellen der Seite mit Nummern. Jede Seite zählt anders, wie im echten Chrome nach jedem Lesen."""
        ab = 1 + 10 * (sorted(self.seiten).index(self.ort) + 1)
        liste = []
        for nr, stelle in enumerate(self.seiten[self.ort].get("stellen", []), ab):
            eintrag = {"nr": nr, **{k: v for k, v in stelle.items() if k not in ("zu", "wirkt")}}
            if stelle["art"] == "link":
                eintrag["ziel"] = self.seiten[stelle["zu"]]["adresse"]
            if stelle["art"] == "feld":
                eintrag = {"sorte": "text", **eintrag, "wert": self.getippt.get(stelle["text"], "")}
            liste.append({"wo": "Inhalt", **eintrag})
        return liste

    def _gehe(self, ziel: str) -> None:
        self.zurueck.append(self.ort)
        self.ort = ziel
        self.besucht.append(ziel)

    def _stelle(self, nr: object) -> dict | None:
        treffer = next((s for s in self._stellen() if s["nr"] == nr), None)
        return next(s for s in self.seiten[self.ort]["stellen"] if s["text"] == treffer["text"]) if treffer else None

    def bearbeite(self, auftrag: dict) -> tuple[str, dict | None]:
        """Führt einen Auftrag aus: (Fehler oder '', Ergebnis)."""
        art, seite = auftrag["art"], self.seiten[self.ort]
        if art == "lies":
            if auftrag.get("adresse"):
                ziel = next((name for name, s in self.seiten.items() if s["adresse"].rstrip("/") == auftrag["adresse"].rstrip("/")), None)
                if ziel is None:
                    return "Diese Seite gibt es nicht", None
                self._gehe(ziel)
                seite = self.seiten[self.ort]
            return "", {"adresse": seite["adresse"], "titel": seite["titel"], "text": seite["text"], "stellen": self._stellen()}
        if art == "gehe":
            ziel = next((name for name, s in self.seiten.items() if s["adresse"].rstrip("/") == auftrag["adresse"].rstrip("/")), None)
            if ziel is None:
                return "Diese Seite gibt es nicht", None
            stelle = next((s for s in seite.get("stellen", []) if s.get("zu") == ziel), None)
            self.geklickt.append(stelle["text"] if stelle else ziel)
            self._gehe(ziel)
            return "", None
        if art == "zurueck":
            if self.zurueck:
                self.ort = self.zurueck.pop()
            return "", None
        if art == "blaettere":
            if seite.get("unten"):
                self._gehe(seite["unten"])
            return "", None
        if art == "sichere":
            self.gesichert.append(self.ort)
            return "", {"pdf": base64.b64encode(b"%PDF probe").decode(), "adresse": seite["adresse"], "titel": seite["titel"]}
        stelle = self._stelle(auftrag.get("stelle"))
        if stelle is None:
            return "Diese Stelle gibt es nicht mehr", None
        if art == "klicke":
            self.geklickt.append(stelle["text"])
            if stelle.get("zu") and stelle.get("wirkt", True):
                self._gehe(stelle["zu"])
            return "", None
        if art == "tippe":
            self.getippt[stelle["text"]] = auftrag.get("wert", "")
            if auftrag.get("absenden") and stelle.get("zu"):
                self._gehe(stelle["zu"])
            return "", None
        return "Das kann der Probe-Chrome nicht", None

    async def sende(self, auftrag: dict) -> None:
        fehler, ergebnis = self.bearbeite(auftrag)
        asyncio.get_running_loop().call_soon(leitung.bestaetige, auftrag["nr"], fehler, ergebnis)

    def melde_an(self, konto_id: UUID) -> None:
        leitung.melde_an(konto_id, self.nummer, self.sende)

    def melde_ab(self, konto_id: UUID) -> None:
        leitung.melde_ab(konto_id, self.nummer)
