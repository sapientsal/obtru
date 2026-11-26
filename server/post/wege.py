"""Die Adressen für Mails und Termine: Überblick, jetzt abrufen, Probe."""

import time
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from server.anbieter import tuer as anbieter
from server.anbindungen import tuer as anbindungen
from server.kern.tuer import aktuelles_konto, demo_anmeldung
from server.post import abruf, probe, ueberblick

router = APIRouter(prefix="/post")
PAUSE_SEKUNDEN = 60
_zuletzt: dict[UUID, float] = {}


@router.get("")
def uebersicht(konto: dict = Depends(aktuelles_konto)) -> dict:
    verbindung = anbindungen.verbindungen(konto).get(abruf.ADAPTER)
    if verbindung is None:
        return {"verbunden": False}
    return {"verbunden": True, "email": verbindung["email"], "status": verbindung["status"], "fehler": verbindung["fehler"],
            "zuletzt_abgerufen_am": verbindung["zuletzt_abgerufen_am"], "heute": ueberblick.heute(), **ueberblick.fuer(konto)}


@router.post("/abrufen")
async def abrufen(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Holt jetzt Neues, statt auf den nächsten Lauf zu warten."""
    jetzt = time.monotonic()
    if jetzt - _zuletzt.get(konto["id"], -PAUSE_SEKUNDEN) < PAUSE_SEKUNDEN:
        raise HTTPException(429, "Ich habe gerade erst abgerufen. Versuch es in einer Minute noch einmal.")
    _zuletzt[konto["id"]] = jetzt
    try:
        ergebnis = await abruf.rufe_ab(konto)
    except anbieter.AnbieterFehler as fehler:
        raise HTTPException(502, str(fehler)) from None
    if ergebnis is None:
        raise HTTPException(409, "Es ist kein Postfach verbunden, oder es wird gerade abgerufen")
    return ergebnis


@router.post("/probe")
async def probe_laufen_lassen(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Prüft an Beispiel-Mails das Einordnen. Nur in der Test-Umgebung."""
    if not demo_anmeldung():
        raise HTTPException(403, "Die Probe gibt es nur in der Test-Umgebung")
    return await probe.pruefe_alle()
