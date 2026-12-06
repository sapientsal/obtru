"""Prüft den Arbeitskopf an Beispielgesprächen: Merkt er sich das Richtige?

Läuft gegen das echte Modell und kostet deshalb ein paar Cent. Die Datenbank
wird dabei nicht berührt.
"""

import asyncio
import tomllib
from pathlib import Path

from server.anbieter import tuer as anbieter
from server.gedaechtnis.arten import FIRMA, ICH
from server.gedaechtnis.lernen import AUFTRAG, Ergebnis

DATEI = Path(__file__).with_name("probefaelle.toml")


def faelle() -> list[dict]:
    return tomllib.loads(DATEI.read_text(encoding="utf-8"))["fall"]


def daten(fall: dict) -> dict:
    gespraech = [{"wer": "Mensch", "text": text} for text in fall["mensch"]]
    gespraech += [{"wer": "Obtru", "text": text} for text in fall.get("obtru", [])]
    bisher = [{"id": f"alt-{nr}", "bereich": "ich", "art": fall.get("bisher_art", "stil"), "text": text, "seit": "2026-09-01",
               "zuletzt_bestaetigt": "2026-10-15"} for nr, text in enumerate(fall.get("bisher", []))]
    return {"gespraech": gespraech, "bisheriges_gedaechtnis": bisher, "arten": {"ich": list(ICH), "firma": list(FIRMA)}}


def beurteile(fall: dict, ergebnis: Ergebnis) -> tuple[bool, str]:
    """Vergleicht das Ergebnis mit der Erwartung. Gibt (bestanden, kurzer Grund) zurück."""
    aenderungen = ergebnis.aenderungen
    kurz = "; ".join(f"{a.aktion} {a.bereich}/{a.art}: {a.text}" for a in aenderungen) or "nichts"
    if fall.get("nichts"):
        return not aenderungen, kurz
    erwartete_aktion = fall.get("aktion") or ("aendern" if fall.get("aendert") else "neu")
    if erwartete_aktion in ("bestaetigen", "beenden", "loeschen"):
        if not aenderungen and fall.get("oder_nichts"):
            return True, kurz
        return any(a.aktion == erwartete_aktion and a.id == "alt-0" for a in aenderungen) and \
            not any(a.aktion == "neu" for a in aenderungen), kurz
    for aenderung in aenderungen:
        passt_text = all(wort.lower() in aenderung.text.lower() for wort in fall.get("soll", []))
        passt_art = aenderung.art == fall.get("art", aenderung.art)
        if aenderung.aktion == erwartete_aktion and aenderung.bereich == fall.get("bereich", "ich") and passt_text and passt_art:
            return True, kurz
    return False, kurz


async def pruefe_alle() -> dict:
    async def einer(fall: dict) -> dict:
        try:
            ergebnis, _ = await anbieter.arbeite(AUFTRAG, daten(fall), Ergebnis)
            bestanden, grund = beurteile(fall, ergebnis)
        except anbieter.AnbieterFehler as fehler:
            bestanden, grund = False, str(fehler)
        return {"name": fall["name"], "bestanden": bestanden, "ergebnis": grund}

    ergebnisse = await asyncio.gather(*(einer(fall) for fall in faelle()))
    return {"bestanden": sum(e["bestanden"] for e in ergebnisse), "anzahl": len(ergebnisse), "faelle": list(ergebnisse)}
