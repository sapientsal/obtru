"""Gemeinsame Bausteine: ein Befund, die Ausnahmen-Datei, die Dateisuche."""

import tomllib
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

FEHLER = "FEHLER"
HINWEIS = "HINWEIS"

UEBERSPRUNGEN = {".git", "node_modules", "dist", ".venv", "__pycache__", ".pytest_cache"}
MINDESTLAENGE_GRUND = 10


@dataclass(frozen=True)
class Befund:
    regel: str
    schwere: str
    ort: str
    text: str

    def zeile(self) -> str:
        return f"{self.schwere:8}{self.regel:16}{self.ort}: {self.text}"


def dateien(wurzel: Path, endungen: set[str]) -> Iterator[Path]:
    """Alle Dateien mit passender Endung, ohne fremde und erzeugte Ordner."""
    for pfad in sorted(wurzel.rglob("*")):
        teile = pfad.relative_to(wurzel).parts
        if any(teil in UEBERSPRUNGEN for teil in teile):
            continue
        if pfad.is_file() and pfad.suffix in endungen:
            yield pfad


def lade_ausnahmen(wurzel: Path) -> tuple[dict[str, dict[str, str]], list[Befund]]:
    """Liest pruefung/ausnahmen.toml. Jede Ausnahme braucht einen Grund.

    Ergebnis: {"dateilaenge": {datei: grund}, "tabelle": {name: grund}}.
    """
    ausnahmen: dict[str, dict[str, str]] = {"dateilaenge": {}, "tabelle": {}}
    befunde: list[Befund] = []
    datei = wurzel / "pruefung" / "ausnahmen.toml"
    if not datei.exists():
        return ausnahmen, befunde
    inhalt = tomllib.loads(datei.read_text(encoding="utf-8"))
    schluessel = {"dateilaenge": "datei", "tabelle": "name"}
    for art, feld in schluessel.items():
        for eintrag in inhalt.get(art, []):
            ziel = str(eintrag.get(feld, "")).strip()
            grund = str(eintrag.get("grund", "")).strip()
            if not ziel or len(grund) < MINDESTLAENGE_GRUND:
                befunde.append(
                    Befund("ausnahmen", FEHLER, "pruefung/ausnahmen.toml",
                           f"Ausnahme '{ziel or '?'}' ({art}) braucht '{feld}' und "
                           f"einen Grund mit mindestens {MINDESTLAENGE_GRUND} Zeichen")
                )
                continue
            ausnahmen[art][ziel] = grund
    return ausnahmen, befunde
