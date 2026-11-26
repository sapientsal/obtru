"""Die Adressen der Hinweise: ansehen, wegräumen, neu prüfen lassen."""

import time
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from server.anbieter import tuer as anbieter
from server.hinweise import ablage, erkennen, probe
from server.kern.tuer import aktuelles_konto, demo_anmeldung, grenze_erreicht, protokolliere

router = APIRouter(prefix="/hinweise")
PAUSE_SEKUNDEN = 300
_zuletzt: dict[UUID, float] = {}


@router.get("")
def uebersicht(konto: dict = Depends(aktuelles_konto)) -> dict:
    return {"hinweise": ablage.liste(konto)}


@router.post("/pruefen")
async def pruefen(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Lässt Obtru jetzt neu hinschauen, statt auf den Lauf am nächsten Morgen zu warten."""
    jetzt = time.monotonic()
    if jetzt - _zuletzt.get(konto["id"], -PAUSE_SEKUNDEN) < PAUSE_SEKUNDEN:
        raise HTTPException(429, "Ich habe gerade erst hingeschaut. Versuch es in ein paar Minuten noch einmal.")
    if grenze_erreicht(konto["firma_id"], "ki_aufrufe"):
        raise HTTPException(402, "Die KI-Aufrufe dieses Monats sind aufgebraucht")
    _zuletzt[konto["id"]] = jetzt
    try:
        anzahl = await erkennen.erzeuge(konto)
    except anbieter.AnbieterFehler as fehler:
        _zuletzt.pop(konto["id"], None)
        raise HTTPException(502, str(fehler)) from None
    return {"hinweise": anzahl}


@router.post("/probe")
async def probe_laufen_lassen(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Prüft an Beispiel-Lagen, ob das Mitdenken stimmt. Nur in der Test-Umgebung."""
    if not demo_anmeldung():
        raise HTTPException(403, "Die Probe gibt es nur in der Test-Umgebung")
    return await probe.pruefe_alle()


@router.post("/{hinweis_id}/weg")
def wegraeumen(hinweis_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    if not ablage.raeume_weg(konto, hinweis_id):
        raise HTTPException(404, "Diesen Hinweis gibt es nicht mehr")
    protokolliere(konto["firma_id"], "hinweise", "weggeraeumt", konto["id"], einzelheiten={"hinweis": str(hinweis_id)})
    return {"status": "weg"}
