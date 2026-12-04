"""Die Adressen des Briefings: das heutige ansehen, neu schreiben lassen, als gehört merken."""

import time
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from server.briefing import ablage, erstellen
from server.kern.tuer import aktuelles_konto, protokolliere

router = APIRouter(prefix="/briefing")
PAUSE_SEKUNDEN = 60
_zuletzt: dict[UUID, float] = {}


@router.get("")
async def heutiges(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Das Briefing von heute. Gibt es noch keines (etwa weil der Morgenlauf noch nicht dran war), entsteht es jetzt."""
    return await erstellen.erstelle(konto)


@router.post("/neu")
async def neu_schreiben(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Schreibt das Briefing mit dem jetzigen Stand neu, etwa am Nachmittag."""
    jetzt = time.monotonic()
    if jetzt - _zuletzt.get(konto["id"], -PAUSE_SEKUNDEN) < PAUSE_SEKUNDEN:
        raise HTTPException(429, "Ich habe das Briefing gerade erst geschrieben. Versuch es in einer Minute noch einmal.")
    _zuletzt[konto["id"]] = jetzt
    briefing = await erstellen.erstelle(konto, neu=True)
    protokolliere(konto["firma_id"], "briefing", "briefing_neu", konto["id"])
    return briefing


@router.post("/gehoert")
def gehoert(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Merkt, dass die Person das heutige Briefing gehört oder gelesen hat. Dann zeigt die Übersicht es kleiner."""
    if not ablage.merke_gehoert(konto, erstellen.heute()):
        raise HTTPException(404, "Für heute gibt es noch kein Briefing")
    protokolliere(konto["firma_id"], "briefing", "briefing_gehoert", konto["id"])
    return {"status": "gehoert"}
