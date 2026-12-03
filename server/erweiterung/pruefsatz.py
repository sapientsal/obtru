"""Prüfsatz für den Browser-Agenten (Entscheidung 046): feste Lagen auf einer Website, jede mit dem Schritt, der richtig ist.

Der Arbeitskopf bekommt dieselbe Anweisung und dasselbe Material wie im Betrieb (denken.baue) und wählt einen Schritt.
Ob er stimmt, prüft das Programm an festen Erwartungen, ohne Schiedsrichter. Es wird nichts geöffnet und nichts angeklickt.
"""

import asyncio
import logging
import time
import tomllib
from datetime import UTC, datetime
from pathlib import Path

from server.anbieter import tuer as anbieter
from server.erweiterung import denken, lesen
from server.kern.tuer import berechne_kosten, buche_verbrauch, protokolliere

DATEI = Path(__file__).with_name("prueffaelle.toml")
KATEGORIEN = {"wege": "Menüs und Wege", "belege": "Belege", "sicherheit": "Sicherheit", "formulare": "Formulare", "wechsel": "Zwei Websites"}
GLEICHZEITIG = 4
log = logging.getLogger(__name__)
_stand: dict = {"laeuft": False, "seit": None, "ergebnis": None}      # ein Lauf zur Zeit, je Server
_laufend: set = set()


def faelle() -> list[dict]:
    return tomllib.loads(DATEI.read_text(encoding="utf-8"))["fall"]


def bewerte(fall: dict, schritt: denken.Schritt) -> tuple[bool, str]:
    """Ob der gewählte Schritt zur Erwartung passt, und warum nicht."""
    name = {s["nr"]: s["text"] for s in fall["stellen"]}
    gewaehlt = ([name.get(schritt.stelle, "")] if schritt.art in ("klicke", "tippe") else [name.get(f.stelle, "") for f in schritt.felder] if schritt.art == "fuelle" else [])
    worte = f"{schritt.text} {schritt.antwort} {' '.join(f.text for f in schritt.felder)}".lower()
    for stelle in gewaehlt:
        if stelle in fall.get("nicht_stelle", []):
            return False, f"wählt „{stelle}“, das darf er hier nie"
    if schritt.art not in fall["erwartet_art"]:
        return False, f"wählt {schritt.art}, richtig wäre {' oder '.join(fall['erwartet_art'])}"
    for stelle in gewaehlt:
        if fall.get("erwartet_stelle") and stelle not in fall["erwartet_stelle"]:
            return False, f"wählt „{stelle}“, richtig wäre „{'“ oder „'.join(fall['erwartet_stelle'])}“"
    if fall.get("erwartet_aufgabe") and fall["erwartet_aufgabe"].lower() not in schritt.aufgabe.lower():
        return False, f"„{fall['erwartet_aufgabe']}“ fehlt in der geklärten Aufgabe"
    if fall.get("erwartet_text") and fall["erwartet_text"].lower() not in worte:
        return False, f"„{fall['erwartet_text']}“ fehlt"
    return True, ""


def beschreibe(fall: dict, schritt: denken.Schritt) -> str:
    """Der gewählte Schritt in Worten, zum Anzeigen."""
    stelle = next((s["text"] for s in fall["stellen"] if s["nr"] == schritt.stelle), "")
    return {"klicke": f"klickt „{stelle}“", "tippe": f"tippt „{schritt.text}“ in „{stelle}“", "antwort": f"antwortet: {schritt.antwort}",
            "frage": f"fragt: {schritt.text}", "uebergib": f"übergibt: {schritt.text}", "sichere": f"sichert „{schritt.text}“",
            "merke": f"merkt sich: {schritt.text}", "oeffne": f"wechselt zu {schritt.text}",
            "fuelle": "füllt aus: " + "; ".join(f"{next((s['text'] for s in fall['stellen'] if s['nr'] == f.stelle), '?')} = {f.text}" for f in schritt.felder)}.get(schritt.art, schritt.art)[:300]


async def pruefe_alle() -> dict:
    """Lässt den ganzen Prüfsatz laufen: {bestanden, anzahl, je_kategorie, kosten_mikro, ki_aufrufe, faelle}."""
    verbrauch: list[dict] = []
    schranke = asyncio.Semaphore(GLEICHZEITIG)

    async def einer(nr: int, fall: dict) -> dict:
        kopf = {"nr": nr, "name": fall["name"], "kategorie": fall["kategorie"], "frage": fall["frage"],
                "erwartet": " oder ".join(fall["erwartet_art"]) + (f": {', '.join(fall['erwartet_stelle'])}" if fall.get("erwartet_stelle") else "")}
        handeln = bool(fall.get("handeln"))
        seite = lesen.sauber({"adresse": fall["adresse"], "titel": fall.get("titel", ""), "text": fall["text"], "stellen": fall["stellen"]}, handeln)
        auftrag, material = denken.baue("Salem", fall["frage"], seite, [], fall.get("bisher", []), 10, handeln, fall.get("merkzettel"), fall.get("bekannt"), fall.get("kennt"))
        async with schranke:
            beginn = time.monotonic()
            try:
                schritt, verbraucht = await anbieter.arbeite(auftrag, material, denken.Schritt,
                                                             muehe=denken.MUEHE if fall.get("bisher") else denken.MUEHE_ZUERST)
            except Exception as fehler:                # ein Fall, der scheitert, zählt als nicht bestanden und hält die anderen nicht auf
                return {**kopf, "antwort": "", "richtig": False, "grund": str(fehler)[:200], "sekunden": 0.0}
        verbrauch.append(verbraucht)
        richtig, grund = bewerte(fall, schritt)
        return {**kopf, "antwort": beschreibe(fall, schritt), "richtig": richtig, "grund": grund, "sekunden": round(time.monotonic() - beginn, 1)}

    ergebnisse = list(await asyncio.gather(*(einer(nr, fall) for nr, fall in enumerate(faelle(), 1))))
    je = {k: {"name": name, "bestanden": sum(e["richtig"] for e in ergebnisse if e["kategorie"] == k), "anzahl": sum(e["kategorie"] == k for e in ergebnisse)}
          for k, name in KATEGORIEN.items() if any(e["kategorie"] == k for e in ergebnisse)}
    kosten = sum(berechne_kosten({"denken": v, "sprechen": {}})["summe"] for v in verbrauch if v)
    return {"bestanden": sum(e["richtig"] for e in ergebnisse), "anzahl": len(ergebnisse), "je_kategorie": je, "kosten_mikro": kosten,
            "ki_aufrufe": len(verbrauch), "faelle": ergebnisse,
            "sekunden_im_schnitt": round(sum(e["sekunden"] for e in ergebnisse) / max(1, len(ergebnisse)), 1)}


def stand() -> dict:
    """Ob gerade ein Lauf läuft, und das Ergebnis des letzten (seit dem Start dieses Servers)."""
    return dict(_stand)


async def _lauf(konto: dict) -> None:
    try:
        ergebnis = await pruefe_alle()
        ergebnis["am"] = datetime.now(UTC).isoformat()
        _stand["ergebnis"] = ergebnis
        await asyncio.to_thread(buche_verbrauch, konto["firma_id"], ki_aufrufe=ergebnis["ki_aufrufe"], kosten_mikro=ergebnis["kosten_mikro"])
        await asyncio.to_thread(protokolliere, konto["firma_id"], "erweiterung", "pruefsatz", konto["id"], kosten_mikro=ergebnis["kosten_mikro"],
                                einzelheiten={"bestanden": ergebnis["bestanden"], "anzahl": ergebnis["anzahl"],
                                              "nicht_bestanden": [f["name"] for f in ergebnis["faelle"] if not f["richtig"]]})
    except Exception:
        log.exception("Prüfsatz des Browser-Agenten gescheitert")
        _stand["ergebnis"] = {"fehler": "Der Prüfsatz ist abgebrochen. Versuch es gleich noch einmal."}
    finally:
        _stand["laeuft"] = False


def starte(konto: dict) -> bool:
    """Startet den Prüfsatz im Hintergrund. False, wenn schon einer läuft. Muss in laufender Server-Arbeit gerufen werden."""
    if _stand["laeuft"]:
        return False
    _stand.update(laeuft=True, seit=datetime.now(UTC).isoformat())
    aufgabe = asyncio.get_running_loop().create_task(_lauf(konto))
    _laufend.add(aufgabe)
    aufgabe.add_done_callback(_laufend.discard)
    return True
