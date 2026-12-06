"""Die Adressen des Archivs: Gespräche durchsuchen, nachlesen und löschen."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from server.archiv import ablage
from server.kern.tuer import aktuelles_konto, protokolliere

router = APIRouter(prefix="/archiv")


@router.get("")
def uebersicht(suche: str = "", konto: dict = Depends(aktuelles_konto)) -> dict:
    return {"gespraeche": ablage.liste(konto, suche[:200]), "aufheben_tage": ablage.AUFHEBEN_TAGE}


@router.get("/{nummer}")
def nachlesen(nummer: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    gespraech = ablage.hole(konto, nummer)
    if gespraech is None:
        raise HTTPException(404, "Dieses Gespräch gibt es nicht (mehr)")
    return gespraech


@router.delete("/{nummer}")
def loeschen(nummer: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    if not ablage.loesche(konto, nummer):
        raise HTTPException(404, "Dieses Gespräch gibt es nicht (mehr)")
    protokolliere(konto["firma_id"], "archiv", "geloescht", konto["id"])
    return {"status": "geloescht"}


@router.delete("")
def alle_loeschen(konto: dict = Depends(aktuelles_konto)) -> dict:
    anzahl = ablage.loesche_alle(konto)
    protokolliere(konto["firma_id"], "archiv", "alle_geloescht", konto["id"], einzelheiten={"anzahl": anzahl})
    return {"status": "geloescht", "anzahl": anzahl}
