"""Prüft den Arbeitskopf an Beispielgesprächen: Erkennt er die richtigen Aufgaben?

Läuft gegen das echte Modell und kostet deshalb ein paar Cent. Die Datenbank
wird dabei nicht berührt.
"""

import asyncio
import tomllib
from pathlib import Path

from server.anbieter import tuer as anbieter
from server.aufgaben.erkennen import AUFTRAG, Ergebnis

DATEI = Path(__file__).with_name("probefaelle.toml")
HEUTE = {"datum": "2026-11-26", "wochentag": "Donnerstag"}
PERSONEN = {"jonas": {"id": "person-jonas", "name": "Jonas Weber"}, "tim": {"id": "person-tim", "name": "Tim Albers"}}


def faelle() -> list[dict]:
    return tomllib.loads(DATEI.read_text(encoding="utf-8"))["fall"]


def daten(fall: dict) -> dict:
    gespraech = [{"wer": "Sprecher", "text": text} for text in fall["mensch"]]
    gespraech += [{"wer": "Obtru", "text": text} for text in fall.get("obtru", [])]
    offen = [{"id": f"offen-{nr}", "titel": titel, "faellig_am": None} for nr, titel in enumerate(fall.get("offen", []))]
    return {"gespraech": gespraech, "heute": HEUTE, "sprecher": "Salem", "offene_aufgaben": offen,
            "personen": list(PERSONEN.values()), "obtru_entwirft_mails": bool(fall.get("postfach"))}


def beurteile(fall: dict, ergebnis: Ergebnis) -> tuple[bool, str]:
    """Vergleicht das Ergebnis mit der Erwartung. Gibt (bestanden, kurzer Grund) zurück."""
    funde = ergebnis.aufgaben
    kurz = "; ".join(
        f"{f.aktion} {f.art}: {f.titel or f.id} [{'gesagt' if f.ausdruecklich else 'nebenbei'}"
        f"{', ' + f.faellig_am if f.faellig_am else ''}{', für ' + f.fuer if f.fuer else ''}]" for f in funde) or "nichts"
    if fall.get("nichts"):
        return not funde, kurz
    if fall.get("erledigt"):
        return [(f.aktion, f.id) for f in funde] == [("erledigt", "offen-0")], kurz
    if len(funde) != fall.get("anzahl", 1):
        return False, kurz
    erwartet_fuer = PERSONEN[fall["fuer"]]["id"] if fall.get("fuer") else None
    for fund in funde:
        passt = (
            fund.aktion == "neu"
            and all(wort.lower() in fund.titel.lower() for wort in fall.get("soll", []))
            and fund.art == fall.get("art", fund.art)
            and fund.ausdruecklich == fall.get("ausdruecklich", fund.ausdruecklich)
            and fund.faellig_am == fall.get("faellig", fund.faellig_am)
            and fund.fuer == erwartet_fuer
        )
        if passt:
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
