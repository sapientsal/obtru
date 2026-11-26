"""Die Adressen für den Test mit festen Sätzen: einsprechen, anhören, Test laufen lassen."""

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from server.kern.tuer import aktuelles_konto, demo_anmeldung
from server.sprache import testlauf, testsaetze, wahl

router = APIRouter()


def nur_im_test() -> None:
    """Stimmaufnahmen werden vorläufig nur in der Test-Umgebung gespeichert."""
    if not demo_anmeldung():
        raise HTTPException(403, "Aufnahmen gibt es nur in der Test-Umgebung")


@router.get("/testsaetze")
def liste(konto: dict = Depends(aktuelles_konto)) -> list[dict]:
    return testsaetze.uebersicht(konto)


@router.put("/testsaetze/{nr}/aufnahme", dependencies=[Depends(nur_im_test)])
async def aufnahme_speichern(nr: int, anfrage: Request, konto: dict = Depends(aktuelles_konto)) -> dict:
    ton = await anfrage.body()
    try:
        testsaetze.speichere_aufnahme(konto, nr, ton)
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None
    return {"status": "gespeichert", "sekunden": round(len(ton) / 32000, 1)}


@router.get("/testsaetze/{nr}/aufnahme")
def aufnahme_lesen(nr: int, konto: dict = Depends(aktuelles_konto)) -> Response:
    ton = testsaetze.lies_aufnahme(konto, nr)
    if ton is None:
        raise HTTPException(404, "Zu diesem Satz gibt es keine Aufnahme")
    return Response(ton, media_type="application/octet-stream")


@router.delete("/testsaetze/aufnahmen")
def aufnahmen_loeschen(konto: dict = Depends(aktuelles_konto)) -> dict:
    return {"geloescht": testsaetze.loesche_aufnahmen(konto)}


@router.post("/testlaeufe", dependencies=[Depends(nur_im_test)])
async def testlauf_starten(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Startet einen Lauf über alle eingesprochenen Sätze, mit der gemerkten Wahl."""
    try:
        return {"id": testlauf.starte(konto, wahl.lies(konto))}
    except ValueError as fehler:
        raise HTTPException(409, str(fehler)) from None


@router.post("/testreihen", dependencies=[Depends(nur_im_test)])
async def testreihe_starten(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Probiert die Regler automatisch durch, ausgehend von der gemerkten Wahl."""
    try:
        return {"reihe": testlauf.starte_reihe(konto, wahl.lies(konto))}
    except ValueError as fehler:
        raise HTTPException(409, str(fehler)) from None


@router.get("/testlaeufe")
def testlaeufe(konto: dict = Depends(aktuelles_konto)) -> dict:
    laeufe = testlauf.liste(konto)
    return {"laeufe": laeufe, "reihen": testlauf.reihen(laeufe)}
