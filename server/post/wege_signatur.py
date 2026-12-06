"""Die Adressen für die Signaturen der Postfächer: ansehen, neu erkennen, bestätigen, ausschalten."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from server.anbieter import tuer as anbieter
from server.kern.tuer import aktuelles_konto
from server.post import faecher, signaturen

router = APIRouter(prefix="/signaturen")


def _fach(konto: dict, postfach_id: UUID) -> dict:
    fach = faecher.nach_id(konto, postfach_id)
    if fach is None:
        raise HTTPException(404, "Dieses Postfach gibt es nicht")
    return fach


@router.get("")
def liste(konto: dict = Depends(aktuelles_konto)) -> dict:
    return {"signaturen": [signaturen.zeige(konto, fach) for fach in faecher.alle(konto)]}


@router.post("/{postfach_id}/erkennen")
async def erkenne(postfach_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Liest die Signatur aus den letzten selbst gesendeten Mails ab. Angehängt wird sie erst nach dem Ja."""
    fach = _fach(konto, postfach_id)
    try:
        await signaturen.erkenne(konto, fach)
    except LookupError as fehler:
        raise HTTPException(409, str(fehler)) from None
    except anbieter.AnbieterFehler as fehler:
        raise HTTPException(502, str(fehler)) from None
    return signaturen.zeige(konto, fach)


class Wahl(BaseModel):
    an: bool


@router.post("/{postfach_id}")
def waehle(postfach_id: UUID, eingabe: Wahl, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Das Ja der Person: Diese Signatur hängt ab jetzt an jeder Mail aus diesem Postfach. Oder ihr Nein."""
    fach = _fach(konto, postfach_id)
    if not signaturen.setze_status(konto, fach["id"], "bestaetigt" if eingabe.an else "aus"):
        raise HTTPException(409, "Für dieses Postfach ist noch keine Signatur erkannt")
    return signaturen.zeige(konto, fach)
