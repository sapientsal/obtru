"""Die Adressen der Anbindungen: ansehen und schalten."""

from collections.abc import Callable

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

from server.anbieter import tuer as anbieter
from server.anbindungen import ablage, outlook, verbindung
from server.kern.tuer import aktuelles_konto, protokolliere

router = APIRouter(prefix="/anbindungen")
_bei_trennen: list[Callable[[dict, str], None]] = []


_bei_verbinden: list[Callable[[dict], None]] = []


def bei_verbinden(danach: Callable[[dict], None]) -> None:
    """Andere Module melden hier an, was direkt nach dem Verbinden geschieht (Konto mit id und firma_id)."""
    _bei_verbinden.append(danach)


def bei_trennen(aufraeumen: Callable[[dict, str], None]) -> None:
    """Andere Module melden hier an, was sie löschen, wenn jemand eine Verbindung trennt (Konto, Adapter)."""
    _bei_trennen.append(aufraeumen)


class Schalter(BaseModel):
    an: bool


@router.get("")
def uebersicht(konto: dict = Depends(aktuelles_konto)) -> dict:
    return {"anbindungen": ablage.stand(konto["firma_id"]), "darf_schalten": konto["rolle"] in ablage.LEITUNG,
            "verbindungen": verbindung.stand(konto), "outlook_eingerichtet": outlook.eingerichtet()}


@router.post("/outlook/verbinden")
def outlook_verbinden(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Gibt die Adresse bei Microsoft zurück, auf der die Person das Lesen erlaubt."""
    try:
        return {"adresse": outlook.anmelde_adresse(konto)}
    except anbieter.AnbieterFehler as fehler:
        raise HTTPException(409, str(fehler)) from None


@router.get("/outlook/rueckweg")
async def outlook_rueckweg(code: str = "", state: str = "", error: str = "") -> RedirectResponse:
    """Hierhin schickt Microsoft die Person nach der Anmeldung zurück. Danach geht es weiter in die Web-App."""
    ziel = f"{outlook.web_adresse()}/?anbindung=outlook"
    if error or not code:
        return RedirectResponse(f"{ziel}&ergebnis=abgebrochen")
    try:
        konto = await outlook.schliesse_ab(code, state)
    except anbieter.AnbieterFehler:
        return RedirectResponse(f"{ziel}&ergebnis=fehler")
    protokolliere(konto["firma_id"], "anbindungen", "verbunden", konto["id"], einzelheiten={"adapter": outlook.ADAPTER})
    for danach in _bei_verbinden:
        danach(konto)
    return RedirectResponse(f"{ziel}&ergebnis=verbunden")


@router.delete("/outlook")
def outlook_trennen(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Trennt das Postfach. Die Zugangsmarken und alles, was daraus gelesen wurde, werden gelöscht."""
    if not verbindung.trenne(konto, outlook.ADAPTER):
        raise HTTPException(404, "Es ist kein Postfach verbunden")
    for aufraeumen in _bei_trennen:
        aufraeumen(konto, outlook.ADAPTER)
    protokolliere(konto["firma_id"], "anbindungen", "getrennt", konto["id"], einzelheiten={"adapter": outlook.ADAPTER})
    return {"status": "getrennt"}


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
