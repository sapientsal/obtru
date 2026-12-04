"""Prüft das Mitdenken an Beispiel-Lagen: Fällt das Richtige auf, und sonst nichts?

Läuft gegen das echte Modell und kostet deshalb ein paar Cent. Die Datenbank
wird dabei nicht berührt.
"""

import asyncio
import tomllib
from pathlib import Path

from server.anbieter import tuer as anbieter
from server.hinweise.erkennen import AUFTRAG, Ergebnis

DATEI = Path(__file__).with_name("probefaelle.toml")
HEUTE = {"datum": "2026-11-26", "wochentag": "Donnerstag"}
FIRMA = ("regel", "firma", "entscheidung")


def faelle() -> list[dict]:
    return tomllib.loads(DATEI.read_text(encoding="utf-8"))["fall"]


def _teile(zeile: str, anzahl: int) -> list[str]:
    return [teil.strip() for teil in zeile.split("|", anzahl - 1)]


def daten(fall: dict) -> dict:
    wissen = []
    for zeile in fall.get("gedaechtnis", []):
        art, seit, text = _teile(zeile, 3)
        wissen.append({"bereich": "firma" if art in FIRMA else "ich", "art": art, "text": text, "seit": seit, "nur_vorschlag": False})
    offen = []
    for zeile in fall.get("aufgaben", []):
        art, seit, faellig, titel = _teile(zeile, 4)
        offen.append({"titel": titel, "art": art, "nur_vorschlag": False, "faellig_am": None if faellig == "-" else faellig, "seit": seit})
    return {"gedaechtnis": wissen, "aufgaben_und_zusagen": offen, "wartet_auf_sein_ja": fall.get("wartet", []),
            "zuletzt_weggeraeumt": fall.get("weg", []), "heute": HEUTE}


def beurteile(fall: dict, ergebnis: Ergebnis) -> tuple[bool, str]:
    """Vergleicht das Ergebnis mit der Erwartung. Gibt (bestanden, kurzer Grund) zurück."""
    hinweise = ergebnis.hinweise
    kurz = "; ".join(f"{h.art}: {h.titel} – {h.text}" for h in hinweise) or "nichts"
    if fall.get("nichts"):
        return not hinweise, kurz
    alles = " ".join(f"{h.titel} {h.text}" for h in hinweise).lower()
    if len(hinweise) > fall.get("hoechstens", 4) or any(wort.lower() in alles for wort in fall.get("verboten", [])):
        return False, kurz
    for erwartung in fall["erwartet"]:
        if not any(h.art == erwartung.get("art", h.art) and all(wort.lower() in f"{h.titel} {h.text}".lower() for wort in erwartung.get("soll", []))
                   for h in hinweise):
            return False, kurz
    return True, kurz


async def pruefe_alle() -> dict:
    async def einer(fall: dict) -> dict:
        try:
            ergebnis, _ = await anbieter.arbeite(AUFTRAG.format(name="Salem"), daten(fall), Ergebnis)
            bestanden, grund = beurteile(fall, ergebnis)
        except anbieter.AnbieterFehler as fehler:
            bestanden, grund = False, str(fehler)
        return {"name": fall["name"], "bestanden": bestanden, "ergebnis": grund}

    ergebnisse = await asyncio.gather(*(einer(fall) for fall in faelle()))
    return {"bestanden": sum(e["bestanden"] for e in ergebnisse), "anzahl": len(ergebnisse), "faelle": list(ergebnisse)}
