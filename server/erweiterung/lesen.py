"""Eine Seite im Chrome der Person lesen (Entscheidung 043, Scheibe 2).

Die Erweiterung liest nur den Obtru-Tab und nur, wenn die Person die Website dafür freigegeben hat (einmal je Website,
Chrome fragt selbst). Hier bekommt das Gelesene eine feste Form und Länge. Der Seitentext wird nicht gespeichert;
was damit geschieht, steht in schritte.py.
"""

import asyncio
from uuid import uuid4

from server.erweiterung import adressen, leitung
from server.kern.tuer import protokolliere

FRIST_SEKUNDEN = 90.0               # so lange darf die Person über die Erlaubnis nachdenken
HOECHSTENS_ZEICHEN = 20000
HOECHSTENS_STELLEN = 120
STAENDE = {"keine_erlaubnis": "abgelehnt", "keine_seite": "keine_seite", "gestoppt": "gestoppt"}


def _stellen(roh: object) -> list[dict]:
    """Die Stellen, die Obtru anklicken darf, wie die Erweiterung sie aufzählt. Links nur mit erlaubter Adresse."""
    liste = []
    for eintrag in roh if isinstance(roh, list) else []:
        if not isinstance(eintrag, dict) or eintrag.get("art") not in ("link", "knopf") or not isinstance(eintrag.get("nr"), int):
            continue
        text = " ".join(str(eintrag.get("text", "")).split())[:80]
        ziel = adressen.bereinige(str(eintrag.get("ziel", ""))) if eintrag["art"] == "link" else ""
        if text and ziel is not None and len(liste) < HOECHSTENS_STELLEN:
            liste.append({"nr": eintrag["nr"], "art": eintrag["art"], "text": text, "ziel": ziel})
    return liste


def sauber(roh: dict | None) -> dict | None:
    """Was die Erweiterung gelesen hat, in fester Form und Länge. None, wenn Adresse oder Text nicht taugen."""
    if not isinstance(roh, dict):
        return None
    adresse = adressen.bereinige(str(roh.get("adresse", "")).split("#")[0])
    zeilen = [" ".join(zeile.split()) for zeile in str(roh.get("text", "")).splitlines()]
    text = "\n".join(zeile for zeile in zeilen if zeile)[:HOECHSTENS_ZEICHEN]
    if adresse is None:
        return None
    return {"adresse": adresse, "titel": " ".join(str(roh.get("titel", "")).split())[:200], "text": text, "stellen": _stellen(roh.get("stellen"))}


async def hole(konto: dict, adresse: str | None = None, mit_stellen: bool = False) -> dict:
    """Lässt die Erweiterung lesen: die Seite im Obtru-Tab oder, mit adresse, diese Seite (sie geht dafür auf).

    Gibt {stand, seite} zurück. stand: gelesen, getrennt (kein Chrome verbunden), abgelehnt (keine Erlaubnis für die
    Website), keine_seite (kein Obtru-Tab offen), gestoppt (die Person hat auf der Seite „Stopp“ getippt) oder fehler.
    seite: adresse, titel, text und mit mit_stellen die Stellen, die Obtru anklicken darf."""
    ergebnis = await leitung.schicke(konto, {"id": uuid4(), "art": "lies", "adresse": adresse or "", "stellen": mit_stellen}, FRIST_SEKUNDEN)
    seite = None
    if ergebnis is None:
        stand = "getrennt"
    elif ergebnis["fehler"]:
        stand = STAENDE.get(ergebnis["fehler"], "fehler")
    else:
        seite = sauber(ergebnis["ergebnis"])
        stand = "gelesen" if seite else "fehler"
    await asyncio.to_thread(protokolliere, konto["firma_id"], "erweiterung", "lies", konto["id"], "ok" if stand == "gelesen" else "fehler",
                            einzelheiten={"adresse": seite["adresse"] if seite else adresse or "", "stand": stand,
                                          "zeichen": len(seite["text"]) if seite else 0})
    return {"stand": stand, "seite": seite}
