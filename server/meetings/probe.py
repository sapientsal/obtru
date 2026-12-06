"""Prüft den Arbeitskopf an Beispiel-Meetings: Nimmt er das Richtige mit?

Läuft gegen das echte Modell und kostet deshalb ein paar Cent. Die Datenbank
wird dabei nicht berührt.
"""

import asyncio
import tomllib
from pathlib import Path

from server.anbieter import tuer as anbieter
from server.meetings.sortieren import AUFTRAG, Ergebnis, Punkt

DATEI = Path(__file__).with_name("probefaelle.toml")
HEUTE = {"datum": "2026-11-26", "wochentag": "Donnerstag"}
PERSONEN = {"jonas": {"id": "person-jonas", "name": "Jonas Weber"}, "tim": {"id": "person-tim", "name": "Tim Albers"}}


def faelle() -> list[dict]:
    return tomllib.loads(DATEI.read_text(encoding="utf-8"))["fall"]


def daten(fall: dict) -> dict:
    mitschrift = [{"wer": wer.strip(), "text": text.strip()} for wer, text in (zeile.split(":", 1) for zeile in fall["zeilen"])]
    return {"art": fall["art"], "mitschrift": mitschrift, "besitzer": "Salem", "heute": HEUTE, "personen": list(PERSONEN.values())}


def passt(erwartung: dict, punkt: Punkt) -> bool:
    """Ob ein gefundener Punkt eine Erwartung erfüllt."""
    if "art" in erwartung and punkt.art != erwartung["art"]:
        return False
    if not all(wort.lower() in punkt.text.lower() for wort in erwartung.get("soll", [])):
        return False
    if "faellig" in erwartung and punkt.faellig_am != erwartung["faellig"]:
        return False
    if "fuer" in erwartung and punkt.fuer != PERSONEN[erwartung["fuer"]]["id"]:
        return False
    if "name" in erwartung and (punkt.fuer or erwartung["name"].lower() not in (punkt.fuer_name or "").lower()):
        return False
    if erwartung.get("selbst") and (punkt.fuer or (punkt.fuer_name and "salem" not in punkt.fuer_name.lower())):
        return False
    if erwartung.get("offen") and (punkt.fuer or punkt.fuer_name):
        return False
    return True


def beurteile(fall: dict, ergebnis: Ergebnis) -> tuple[bool, str]:
    """Vergleicht das Ergebnis mit der Erwartung. Gibt (bestanden, kurzer Grund) zurück."""
    punkte = ergebnis.punkte
    kurz = "; ".join(
        f"{p.art}: {p.text}" + (f" [{', '.join(str(w) for w in (p.fuer or p.fuer_name, p.faellig_am) if w)}]"
                                if p.fuer or p.fuer_name or p.faellig_am else "") for p in punkte) or "nichts"
    if fall.get("nichts"):
        return not punkte, kurz
    if len(punkte) > fall.get("hoechstens", len(punkte)):
        return False, kurz
    return all(any(passt(erwartung, punkt) for punkt in punkte) for erwartung in fall["erwartet"]), kurz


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
