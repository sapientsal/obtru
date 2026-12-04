"""Die Adressen für Freigaben: Liste, Ja, Nein."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from server.freigaben import ablage, ablauf
from server.kern.tuer import aktuelles_konto

router = APIRouter(prefix="/freigaben")


@router.get("")
def offene(alle: bool = False, konto: dict = Depends(aktuelles_konto)) -> list[dict]:
    return ablage.liste(konto, nur_offene=not alle)


def _entscheide(konto: dict, freigabe_id: UUID, ja: bool) -> dict:
    freigabe = ablauf.entscheide(konto, freigabe_id, ja)
    if freigabe is None:
        raise HTTPException(404, "Diese Freigabe gibt es nicht oder sie ist schon entschieden")
    return freigabe


@router.post("/{freigabe_id}/ja")
def ja(freigabe_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    return _entscheide(konto, freigabe_id, True)


@router.post("/{freigabe_id}/nein")
def nein(freigabe_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    return _entscheide(konto, freigabe_id, False)
