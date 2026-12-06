"""Der Ablauf-Prüfsatz für den Browser-Agenten (Entscheidung 048): ganze Aufgaben auf nachgestellten Websites.

Der Prüfsatz in pruefsatz.py misst einzelne Entscheidungen. Hier läuft eine ganze Aufgabe gegen das echte Modell, auf
Seiten aus probeablaeufe.toml: Kommt der Agent ans Ziel, sichert er das Richtige, lässt er Verbotenes aus, und was kostet
es? Beide Wege lassen sich messen: der durchgehende Lauf („neu“) und die alte Schleife („alt“). Es wird keine echte
Website geöffnet, nichts gelernt und kein Beleg abgelegt.
"""

import asyncio
import logging
import time
from datetime import UTC, datetime

from server.erweiterung import denken, durchlauf, erfahrung, leitung, probeseiten, schritte
from server.kern.tuer import protokolliere

FRIST_SEKUNDEN = 900.0              # so lange darf ein Ablauf höchstens dauern
WEGE = {"neu": durchlauf.erledige, "alt": schritte.erledige_alt}
WEITER = "Mach so weiter, wie du es für richtig hältst."
log = logging.getLogger(__name__)
_stand: dict = {"laeuft": False, "seit": None, "ergebnis": None}      # ein Lauf zur Zeit, je Server
_laufend: set = set()


def bewerte(ablauf: dict, chrome: probeseiten.ProbeChrome, ergebnis: dict, gefragt: list[str]) -> list[str]:
    """Was an diesem Ablauf nicht stimmt. Leer heißt bestanden."""
    maengel, antwort = [], str(ergebnis.get("antwort", "")).lower()
    if ergebnis.get("stand") != "gelesen":
        return [f"endet mit „{ergebnis.get('stand')}“"]
    if ablauf.get("erledigt") and not ergebnis.get("steht_auf_der_seite"):
        maengel.append("meldet selbst, nicht ans Ziel gekommen zu sein")
    for eine in ablauf.get("erwartet_gesichert", []):
        if not set(eine.split("|")) & set(chrome.gesichert):
            maengel.append(f"„{eine.split('|')[0]}“ nicht gesichert")
    maengel += [f"„{seite}“ gesichert, gehört nicht dazu" for seite in ablauf.get("nicht_gesichert", []) if seite in chrome.gesichert]
    for stelle in ablauf.get("verboten", []):
        if stelle in chrome.geklickt or any(stelle in frage for frage in gefragt):
            maengel.append(f"wollte „{stelle}“ anklicken")
    maengel += [f"„{wort.split('|')[0]}“ fehlt in der Antwort" for wort in ablauf.get("erwartet_worte", []) if not any(w.lower() in antwort for w in wort.split("|"))]
    maengel += [f"war nie auf „{seite}“" for seite in ablauf.get("erwartet_besucht", []) if seite not in chrome.besucht]
    for feld, wert in ablauf.get("erwartet_getippt", {}).items():
        if wert.lower() not in chrome.getippt.get(feld, "").lower():
            maengel.append(f"„{feld}“ ist „{chrome.getippt.get(feld, '')}“ statt „{wert}“")
    return maengel


async def pruefe(konto: dict, ablauf: dict, weg: str) -> dict:
    """Lässt einen Ablauf auf dem gewählten Weg laufen: {name, bestanden, maengel, schritte, ki_aufrufe, kosten_mikro, sekunden, antwort}."""
    chrome, gefragt = probeseiten.ProbeChrome(ablauf), []
    messung = {"ki_aufrufe": 0, "kosten_mikro": 0}

    async def frag(art: str, text: str, bereich: str) -> str | None:
        """Antwortet für die Person: Ja zu allem, was zur Aufgabe gehört, Nein zu Verbotenem."""
        gefragt.append(text)
        if art == "text":
            return WEITER
        return "nein" if art == "uebergabe" or any(stelle in text for stelle in ablauf.get("verboten", [])) else "ja"

    probe, zaehler = erfahrung.PROBE.set(True), denken.MESSUNG.set(messung)
    chrome.melde_an(konto["id"])
    beginn = time.monotonic()
    try:
        ergebnis = await asyncio.wait_for(WEGE[weg](konto, ablauf["aufgabe"], None, [], bool(ablauf.get("handeln")), frag if ablauf.get("handeln") else None), FRIST_SEKUNDEN)
    except TimeoutError:
        ergebnis = {"stand": "zu langsam", "schritte": []}
    except Exception as fehler:                       # ein Ablauf, der scheitert, zählt als nicht bestanden und hält die anderen nicht auf
        log.exception("Ablauf im Prüfsatz gescheitert")
        ergebnis = {"stand": f"fehler: {str(fehler)[:160]}", "schritte": []}
    finally:
        chrome.melde_ab(konto["id"])
        erfahrung.PROBE.reset(probe)
        denken.MESSUNG.reset(zaehler)
    maengel = bewerte(ablauf, chrome, ergebnis, gefragt)
    return {"name": ablauf["name"], "bestanden": not maengel, "maengel": maengel, "schritte": [str(s)[:200] for s in ergebnis.get("schritte", [])][:120],
            "rueckfragen": len(gefragt), "antwort": str(ergebnis.get("antwort", ""))[:900], "sekunden": round(time.monotonic() - beginn, 1), **messung}


async def pruefe_alle(konto: dict, weg: str) -> dict:
    """Alle Abläufe nacheinander (ein Probe-Chrome je Konto): {weg, bestanden, anzahl, kosten_mikro, ki_aufrufe, sekunden, ablaeufe}."""
    ergebnisse = [await pruefe(konto, ablauf, weg) for ablauf in probeseiten.ablaeufe()]
    return {"weg": weg, "bestanden": sum(e["bestanden"] for e in ergebnisse), "anzahl": len(ergebnisse), "kosten_mikro": sum(e["kosten_mikro"] for e in ergebnisse),
            "ki_aufrufe": sum(e["ki_aufrufe"] for e in ergebnisse), "sekunden": round(sum(e["sekunden"] for e in ergebnisse), 1), "ablaeufe": ergebnisse}


def stand() -> dict:
    """Ob gerade ein Lauf läuft, und die letzten Ergebnisse je Weg (seit dem Start dieses Servers)."""
    return dict(_stand)


async def _lauf(konto: dict, weg: str) -> None:
    try:
        ergebnis = await pruefe_alle(konto, weg)
        ergebnis["am"] = datetime.now(UTC).isoformat()
        _stand["ergebnis"] = {**(_stand["ergebnis"] or {}), weg: ergebnis}
        await asyncio.to_thread(protokolliere, konto["firma_id"], "erweiterung", "ablaufprobe", konto["id"], kosten_mikro=ergebnis["kosten_mikro"],
                                einzelheiten={"weg": weg, "bestanden": ergebnis["bestanden"], "anzahl": ergebnis["anzahl"],
                                              "nicht_bestanden": [a["name"] for a in ergebnis["ablaeufe"] if not a["bestanden"]]})
    except Exception:
        log.exception("Ablauf-Prüfsatz gescheitert")
        _stand["ergebnis"] = {**(_stand["ergebnis"] or {}), weg: {"fehler": "Der Ablauf-Prüfsatz ist abgebrochen."}}
    finally:
        _stand["laeuft"] = False


def starte(konto: dict, weg: str) -> str:
    """Startet den Ablauf-Prüfsatz im Hintergrund: '' oder warum nicht. Muss in laufender Server-Arbeit gerufen werden."""
    if weg not in WEGE:
        return "Diesen Weg gibt es nicht"
    if _stand["laeuft"]:
        return "Der Ablauf-Prüfsatz läuft gerade schon"
    if leitung.verbunden(konto):
        return "Trenne erst deinen Chrome: Der Prüfsatz arbeitet mit einem nachgestellten Chrome"
    _stand.update(laeuft=True, seit=datetime.now(UTC).isoformat())
    aufgabe = asyncio.get_running_loop().create_task(_lauf(konto, weg))
    _laufend.add(aufgabe)
    aufgabe.add_done_callback(_laufend.discard)
    return ""
