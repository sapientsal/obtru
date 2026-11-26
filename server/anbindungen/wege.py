"""Die Adressen der Anbindungen: ansehen und schalten."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from server.anbindungen import ablage
from server.kern.tuer import aktuelles_konto, protokolliere

router = APIRouter(prefix="/anbindungen")


class Schalter(BaseModel):
    an: bool


@router.get("")
def uebersicht(konto: dict = Depends(aktuelles_konto)) -> dict:
    return {"anbindungen": ablage.stand(konto["firma_id"]), "darf_schalten": konto["rolle"] in ablage.LEITUNG}


@router.put("/{adapter}")
def schalten(adapter: str, eingabe: Schalter, konto: dict = Depends(aktuelles_konto)) -> dict:
    try:
        if not ablage.schalte(konto, adapter, eingabe.an):
            raise HTTPException(403, "Anbindungen schaltet nur die Leitung")
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None
    protokolliere(konto["firma_id"], "anbindungen", "eingeschaltet" if eingabe.an else "ausgeschaltet", konto["id"],
                  einzelheiten={"adapter": adapter})
    return {"eingeschaltet": eingabe.an}
