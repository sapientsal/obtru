"""Eine Seite im Chrome der Person lesen (Entscheidung 043, Scheibe 2).

Die Erweiterung liest nur den Obtru-Tab und nur, wenn die Person die Website dafür freigegeben hat (einmal je Website,
Chrome fragt selbst). Hier bekommt das Gelesene eine feste Form und Länge. Der Seitentext wird nicht gespeichert;
was damit geschieht, steht in schritte.py.
"""

import asyncio
import base64
import binascii
from uuid import uuid4

from server.erweiterung import adressen, leitung, orte
from server.kern.tuer import protokolliere

FRIST_SEKUNDEN = 90.0               # so lange darf die Person über die Erlaubnis nachdenken
HOECHSTENS_ZEICHEN = 20000
HOECHSTENS_STELLEN = 220
HOECHSTENS_BILD = 2 * 1024 * 1024      # das Bildschirmfoto für den Arbeitskopf
HOECHSTENS_BELEG = 12 * 1024 * 1024    # eine gesicherte Seite als PDF
STAENDE = {"keine_erlaubnis": "abgelehnt", "keine_seite": "keine_seite", "gestoppt": "gestoppt"}


def _kurz(wert: object, laenge: int) -> str:
    return " ".join(str(wert or "").split())[:laenge]


def _stellen(roh: object, handeln: bool = False) -> list[dict]:
    """Die Stellen, wie die Erweiterung sie aufzählt, in fester Form. Links nur mit erlaubter Adresse; Felder und
    Aktionen (was abschickt oder verändert) nur, wenn Obtru gerade handeln darf."""
    liste, arten = [], ("link", "knopf", "feld", "aktion") if handeln else ("link", "knopf")
    for eintrag in roh if isinstance(roh, list) else []:
        if not isinstance(eintrag, dict) or eintrag.get("art") not in arten or not isinstance(eintrag.get("nr"), int):
            continue
        art, text = eintrag["art"], _kurz(eintrag.get("text"), 80)
        ziel = adressen.bereinige(str(eintrag.get("ziel", ""))) if art == "link" else ""
        if not text or ziel is None or len(liste) >= HOECHSTENS_STELLEN:
            continue
        stelle = {"nr": eintrag["nr"], "art": art, "text": text, "ziel": ziel, "wo": _kurz(eintrag.get("wo"), 80)}
        if art == "aktion":
            stelle["sendet"] = eintrag.get("sendet") is not False       # nur ein ausdrückliches „sendet nicht“ der Erweiterung zählt
            stelle["suche"] = eintrag.get("suche") is True              # der Knopf einer reinen Suchleiste
        if art == "feld":
            if eintrag.get("sorte") not in ("text", "auswahl", "haken"):
                continue
            optionen = eintrag.get("optionen") if isinstance(eintrag.get("optionen"), list) else []
            stelle |= {"sorte": eintrag["sorte"], "wert": _kurz(eintrag.get("wert"), 120), "suche": eintrag.get("suche") is True, "vorschlaege": eintrag.get("vorschlaege") is True,
                       "optionen": [_kurz(wahl, 60) for wahl in optionen[:25]]}
        liste.append(stelle)
    return liste


def sauber(roh: dict | None, handeln: bool = False) -> dict | None:
    """Was die Erweiterung gelesen hat, in fester Form und Länge. None, wenn Adresse oder Text nicht taugen."""
    if not isinstance(roh, dict):
        return None
    adresse = adressen.bereinige(str(roh.get("adresse", "")).split("#")[0])
    zeilen = [" ".join(zeile.split()) for zeile in str(roh.get("text", "")).splitlines()]
    text = "\n".join(zeile for zeile in zeilen if zeile)[:HOECHSTENS_ZEICHEN]
    if adresse is None:
        return None
    bilder = roh.get("bilder") if isinstance(roh.get("bilder"), list) else []
    return {"adresse": adresse, "titel": _kurz(roh.get("titel"), 200), "text": text, "stellen": _stellen(roh.get("stellen"), handeln),
            "bilder": [bild for bild in (_kurz(b, 60) for b in bilder[:25]) if bild]}


def bytes_aus(wert: object, hoechstens: int) -> bytes | None:
    """Was die Erweiterung als Base64 schickt (Foto, PDF), als Bytes. None, wenn es fehlt, nicht stimmt oder zu groß ist."""
    if not isinstance(wert, str) or not wert or len(wert) > hoechstens * 4 // 3 + 8:
        return None
    try:
        return base64.b64decode(wert, validate=True) or None
    except (binascii.Error, ValueError):
        return None


async def sichere(konto: dict) -> dict:
    """Lässt die Erweiterung die Seite im Obtru-Tab als PDF und Bild sichern (Entscheidung 046): {fehler, pdf, bild, adresse, titel}."""
    ergebnis = await leitung.schicke(konto, {"id": uuid4(), "art": "sichere", "adresse": ""}, FRIST_SEKUNDEN)
    if ergebnis is None or ergebnis["fehler"]:
        return {"fehler": "getrennt" if ergebnis is None else ergebnis["fehler"], "pdf": None, "bild": None, "adresse": "", "titel": ""}
    roh = ergebnis["ergebnis"] or {}
    pdf, bild = bytes_aus(roh.get("pdf"), HOECHSTENS_BELEG), bytes_aus(roh.get("bild"), HOECHSTENS_BILD)
    adresse = adressen.bereinige(str(roh.get("adresse", "")).split("#")[0]) or ""
    return {"fehler": "" if (pdf or bild) and adresse else "Die Seite ließ sich nicht sichern", "pdf": pdf, "bild": bild, "adresse": adresse,
            "titel": _kurz(roh.get("titel"), 200)}


async def hole(konto: dict, adresse: str | None = None, mit_stellen: bool = False, handeln: bool = False, sehen: bool = False) -> dict:
    """Lässt die Erweiterung lesen: die Seite im Obtru-Tab oder, mit adresse, diese Seite (sie geht dafür auf).

    Gibt {stand, seite} zurück. stand: gelesen, getrennt (kein Chrome verbunden), abgelehnt (keine Erlaubnis für die
    Website), keine_seite (kein Obtru-Tab offen), gestoppt (die Person hat auf der Seite „Stopp“ getippt) oder fehler.
    seite: adresse, titel, text, bilder und mit mit_stellen die Stellen, die Obtru anklicken darf. Mit handeln auch Felder
    und Stellen, die etwas abschicken (Scheibe 4). Mit sehen schickt die Erweiterung ein Bildschirmfoto mit (bild, Bytes oder
    None), auf dem die Nummern der Stellen stehen; es geht nur an den Arbeitskopf und wird nicht gespeichert."""
    ergebnis = await leitung.schicke(konto, {"id": uuid4(), "art": "lies", "adresse": adresse or "", "stellen": mit_stellen, "handeln": handeln, "sehen": sehen},
                                     FRIST_SEKUNDEN)
    seite, bild = None, None
    if ergebnis is None:
        stand = "getrennt"
    elif ergebnis["fehler"]:
        stand = STAENDE.get(ergebnis["fehler"], "fehler")
    else:
        seite = sauber(ergebnis["ergebnis"], handeln)
        stand = "gelesen" if seite else "fehler"
        bild = bytes_aus((ergebnis["ergebnis"] or {}).get("bild"), HOECHSTENS_BILD) if seite and sehen else None
    if seite:
        await asyncio.to_thread(orte.merke, konto, adressen.bereich(seite["adresse"]), seite["titel"])
    await asyncio.to_thread(protokolliere, konto["firma_id"], "erweiterung", "lies", konto["id"], "ok" if stand == "gelesen" else "fehler",
                            einzelheiten={"adresse": seite["adresse"] if seite else adresse or "", "stand": stand,
                                          "zeichen": len(seite["text"]) if seite else 0, "gesehen": bild is not None})
    return {"stand": stand, "seite": seite, "bild": bild}
