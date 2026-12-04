"""Prüft die Auswertung an Beispiel-Anrufen: Erkennt sie den Verkäufer, das Ergebnis, die Kundenart, die Einwände?

Läuft gegen das echte Modell und kostet deshalb ein paar Cent. Die Datenbank wird dabei nicht berührt.
"""

import asyncio
import tomllib
from datetime import datetime
from pathlib import Path

from server.anbieter import tuer as anbieter
from server.anrufe import auswerten

AM = datetime(2026, 12, 4, 11, 0)          # die Fälle rechnen von diesem Freitag aus
DATEI = Path(__file__).with_name("probefaelle.toml")


def faelle() -> list[dict]:
    return tomllib.loads(DATEI.read_text(encoding="utf-8"))["fall"]


def mitschrift(fall: dict) -> list[dict]:
    return [{"wer": wer.strip(), "text": text.strip()} for wer, text in (zeile.split(":", 1) for zeile in fall["zeilen"])]


def beurteile(fall: dict, auswertung: dict) -> list[str]:
    """Was an der Auswertung nicht zur Erwartung passt. Leer heißt bestanden."""
    maengel = []
    if auswertung["verkaeufer"] != fall["verkaeufer"]:
        maengel.append(f"hält „{auswertung['verkaeufer']}“ für den Verkäufer")
    if auswertung["ergebnis"] not in fall["ergebnis"]:
        maengel.append(f"Ergebnis {auswertung['ergebnis']} statt {' oder '.join(fall['ergebnis'])}")
    art = auswertung["kundenart"]
    for feld in ("typ", "rolle", "interesse"):
        if feld in fall and art[feld] not in fall[feld]:
            maengel.append(f"Kundenart {feld}: {art[feld]} statt {' oder '.join(fall[feld])}")
    von, bis = fall["gesamt"]
    if not von <= auswertung["gesamt"] <= bis:
        maengel.append(f"Gesamtnote {auswertung['gesamt']}, erwartet {von} bis {bis}")
    noten = {p["phase"]: p["note"] for p in auswertung["phasen"]}
    for phase, (tief, hoch) in fall.get("phasen", {}).items():
        if not tief <= noten[phase] <= hoch:
            maengel.append(f"Phase {phase}: Note {noten[phase]}, erwartet {tief} bis {hoch}")
    einwaende = " ".join(f"{e['einwand']} {e['zitat']}" for e in auswertung["einwaende"]).lower()
    maengel += [f"Einwand „{wort.split('|')[0]}“ nicht erkannt" for wort in fall.get("einwaende", []) if not any(w.lower() in einwaende for w in wort.split("|"))]
    if len(auswertung["einwaende"]) > fall.get("hoechstens_einwaende", 8):
        maengel.append(f"{len(auswertung['einwaende'])} Einwände, das sind zu viele")
    alles = " ".join([auswertung["zusammenfassung"], auswertung["naechstes_mal"], *auswertung["vorbereitung"], *auswertung["bedarf"],
                      *(f"{v['punkt']} {v['besser']}" for v in auswertung["verbesserungen"])]).lower()
    maengel += [f"„{wort.split('|')[0]}“ kommt nirgends vor" for wort in fall.get("soll", []) if not any(w.lower() in alles for w in wort.split("|"))]
    schritte = [f"{f['art']} {f['wann']}" for f in auswertung.get("folgeschritte", [])]
    maengel += [f"Folgeschritt „{soll}“ fehlt (gefunden: {', '.join(schritte) or 'keiner'})" for soll in fall.get("folgen", []) if not any(s.startswith(soll) for s in schritte)]
    if fall.get("leer") and (auswertung["verbesserungen"] or auswertung["einwaende"] or auswertung["staerken"]):
        maengel.append("wertet ein Gespräch aus, das kein Kundengespräch ist")
    if not fall.get("leer"):
        if not auswertung["verbesserungen"] or not all(v["besser"] for v in auswertung["verbesserungen"]):
            maengel.append("Verbesserung ohne konkreten besseren Weg")
        if not any(v["zitat"] for v in auswertung["verbesserungen"]) and not any(s["zitat"] for s in auswertung["staerken"]):
            maengel.append("kein einziges Zitat, das in der Mitschrift steht")
    return maengel


async def pruefe_alle() -> dict:
    async def einer(fall: dict) -> dict:
        zeilen = mitschrift(fall)
        try:
            auswertung, _ = await auswerten.beurteile("Salem Rmeihi", zeilen, AM)
            maengel = beurteile(fall, auswertung)
        except anbieter.AnbieterFehler as fehler:
            auswertung, maengel = {}, [str(fehler)]
        return {"name": fall["name"], "bestanden": not maengel, "maengel": maengel, "auswertung": auswertung,
                "kennzahlen": auswerten.kennzahlen(zeilen, auswertung.get("verkaeufer", ""))}

    ergebnisse = await asyncio.gather(*(einer(fall) for fall in faelle()))
    return {"bestanden": sum(e["bestanden"] for e in ergebnisse), "anzahl": len(ergebnisse), "faelle": list(ergebnisse)}
