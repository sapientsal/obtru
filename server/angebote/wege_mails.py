"""Die Adressen der Mails an Händler: ansehen, ändern, verwerfen, schreiben lassen, freigeben und senden."""

import asyncio
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from server.angebote import antworten, entwerfen, senden
from server.kern.tuer import aktuelles_konto

router = APIRouter(prefix="/mails")
_laufend: set = set()


def _im_hintergrund(arbeit) -> None:
    aufgabe = asyncio.get_running_loop().create_task(arbeit)
    _laufend.add(aufgabe)
    aufgabe.add_done_callback(_laufend.discard)


@router.get("")
def uebersicht(konto: dict = Depends(aktuelles_konto)) -> dict:
    return {"mails": senden.liste(konto), "zahl": senden.zahl(konto), "schreibt": entwerfen.stand(konto)}


@router.get("/zahl")
def zahl(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Für die Zeile oben auf „Heute“: bereitliegende Mails und neue Antworten der Händler."""
    return {**senden.zahl(konto), "antworten": len(antworten.liste(konto, nur_offene=True))}


@router.get("/antworten")
def antworten_ansehen(konto: dict = Depends(aktuelles_konto)) -> list[dict]:
    return antworten.liste(konto)


@router.post("/antworten/abrufen", status_code=202)
async def antworten_abrufen(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Jetzt nach Antworten schauen, statt auf den stündlichen Lauf zu warten."""
    _im_hintergrund(antworten.hole(konto))
    return {"status": "laeuft"}


@router.post("/antworten/{antwort_id}/erledigt")
def antwort_erledigt(antwort_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    if not antworten.erledige(konto, antwort_id):
        raise HTTPException(404, "Diese Antwort gibt es nicht")
    return {"status": "erledigt"}


@router.post("/schreiben", status_code=202)
async def schreiben(neu: bool = False, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Entwürfe für alle Händler mit neuen passenden Listen schreiben lassen. neu: auch die übrigen Entwürfe neu schreiben,
    außer den von Hand geänderten."""
    _im_hintergrund(entwerfen.erstelle(konto, neu))
    return {"status": "laeuft"}


class Aenderung(BaseModel):
    betreff: str
    text: str


@router.put("/{mail_id}")
def aendern(mail_id: UUID, eingabe: Aenderung, konto: dict = Depends(aktuelles_konto)) -> dict:
    try:
        geaendert = senden.aendere(konto, mail_id, eingabe.betreff, eingabe.text, korrektur="von_hand")
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None
    if not geaendert:
        raise HTTPException(404, "Diesen Entwurf gibt es nicht (mehr)")
    return {"status": "geaendert"}


@router.post("/{mail_id}/verwerfen")
def verwerfen(mail_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    if not senden.verwirf(konto, mail_id, von_hand=True):
        raise HTTPException(404, "Diesen Entwurf gibt es nicht (mehr)")
    return {"status": "verworfen"}


class Freigabe(BaseModel):
    mails: list[UUID]


@router.post("/freigeben", status_code=202)
async def freigeben(eingabe: Freigabe, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Das Ja: Genau diese Mails gehen raus. Gesendet wird im Hintergrund, eine nach der anderen."""
    if not eingabe.mails:
        raise HTTPException(422, "Keine Mails ausgewählt")
    try:
        anzahl = await asyncio.to_thread(senden.freigeben, konto, eingabe.mails)
    except senden.NichtErlaubt as fehler:
        raise HTTPException(403, str(fehler)) from None
    _im_hintergrund(senden.sende_freigegebene(konto))
    return {"freigegeben": anzahl}
