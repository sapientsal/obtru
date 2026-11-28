"""Die Adressen der Angebotslisten: ansehen, hochladen, aus Gmail abrufen, einstellen, löschen."""

import asyncio
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel

from server.anbindungen import tuer as anbindungen
from server.angebote import ablage, abholen
from server.kern.tuer import aktuelles_konto, protokolliere

router = APIRouter(prefix="/angebote")


@router.get("")
def uebersicht(konto: dict = Depends(aktuelles_konto)) -> dict:
    return {"listen": ablage.liste(konto), "einstellungen": ablage.einstellungen(konto),
            "gmail": anbindungen.gmail_zugang(konto) is not None}


@router.put("", status_code=201)
async def hochladen(name: str, request: Request, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Eine Liste hochladen, roh im Körper der Anfrage, der Dateiname als Angabe in der Adresse."""
    if not name.lower().endswith(abholen.ENDUNGEN):
        raise HTTPException(422, "Bitte eine Excel-Datei (.xlsx) oder CSV-Datei hochladen")
    try:
        nummer = await asyncio.to_thread(abholen.nimm_auf, konto, name, await request.body(), "hochgeladen")
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None
    if nummer is None:
        raise HTTPException(409, "Diese Datei ist schon hochgeladen")
    return {"id": nummer}


@router.post("/abrufen")
async def abrufen(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Jetzt in Gmail nach neuen Listen schauen, statt auf den nächsten Lauf zu warten."""
    ergebnis = await abholen.hole_ab(konto)
    if ergebnis["status"] == "kein_gmail":
        raise HTTPException(409, "Gmail ist nicht verbunden. Das geht unter Anbindungen.")
    if ergebnis["status"] == "kein_absender":
        raise HTTPException(409, "Trag erst ein, von wem die Listen per Mail kommen")
    if ergebnis["status"] == "fehler":
        raise HTTPException(502, ergebnis["fehler"])
    return ergebnis


class Einstellungen(BaseModel):
    listen_von: str


@router.put("/einstellungen")
def einstellen(eingabe: Einstellungen, konto: dict = Depends(aktuelles_konto)) -> dict:
    von = eingabe.listen_von.strip().lower()
    if not von or " " in von or '"' in von or len(von) > 120:
        raise HTTPException(422, "Bitte eine Adresse oder Domain eintragen, zum Beispiel lieferant.de")
    ablage.setze_einstellungen(konto, von)
    protokolliere(konto["firma_id"], "angebote", "einstellungen", konto["id"], einzelheiten={"listen_von": von})
    return ablage.einstellungen(konto)


def _liste(konto: dict, listen_id: UUID) -> dict:
    gefunden = ablage.hole(konto, listen_id)
    if gefunden is None:
        raise HTTPException(404, "Diese Liste gibt es nicht")
    return gefunden


@router.get("/{listen_id}")
def ansehen(listen_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    return {k: v for k, v in _liste(konto, listen_id).items() if k != "daten"}


@router.get("/{listen_id}/datei")
def datei(listen_id: UUID, konto: dict = Depends(aktuelles_konto)) -> Response:
    liste = _liste(konto, listen_id)
    return Response(bytes(liste["daten"]), media_type=liste["typ"], headers={
        "Content-Disposition": f"attachment; filename*=UTF-8''{quote(liste['name'])}",
        "Cache-Control": "no-store"})


@router.delete("/{listen_id}")
def loeschen(listen_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    if not ablage.loesche(konto, listen_id):
        raise HTTPException(404, "Diese Liste gibt es nicht")
    protokolliere(konto["firma_id"], "angebote", "liste_geloescht", konto["id"])
    return {"status": "geloescht"}
