"""Die Adressen der Rückmeldungen: die eigene Liste der Person, und für die Entwicklung der Abruf über den Admin-Zugang."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from server.kern.tuer import admin_zugang, aktuelles_konto, protokolliere
from server.rueckmeldung import ablage

router = APIRouter()


class Testphase(BaseModel):
    email: str = Field(default="", max_length=200)
    firma: str = Field(default="", max_length=200)
    an: bool = True


class Status(BaseModel):
    status: str = Field(max_length=20)
    notiz: str = Field(default="", max_length=500)


@router.get("/rueckmeldungen")
def eigene(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Ob die Person in der Testphase ist, und was sie Obtru bisher als falsch gemeldet hat."""
    return {"testphase": ablage.in_testphase(konto), "liste": ablage.liste(konto)}


@router.delete("/rueckmeldungen/{nummer}")
def loeschen(nummer: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    if not ablage.loesche(konto, nummer):
        raise HTTPException(404, "Diese Rückmeldung gibt es nicht (mehr)")
    protokolliere(konto["firma_id"], "rueckmeldung", "geloescht", konto["id"])
    return {"status": "geloescht"}


@router.get("/admin/rueckmeldungen")
def fuer_die_entwicklung(status: str = "", _: str = Depends(admin_zugang)) -> list[dict]:
    """Alle Rückmeldungen mit ihrem Ausschnitt. Nur Konten in der Testphase erzeugen welche."""
    return ablage.alle(status if status in ablage.STATUS else "")


@router.post("/admin/rueckmeldungen/{nummer}")
def bearbeitet(nummer: UUID, eingabe: Status, _: str = Depends(admin_zugang)) -> dict:
    try:
        gefunden = ablage.setze_status(nummer, eingabe.status, eingabe.notiz)
    except ValueError as grund:
        raise HTTPException(422, str(grund)) from grund
    if not gefunden:
        raise HTTPException(404, "Diese Rückmeldung gibt es nicht (mehr)")
    return {"status": eingabe.status}


@router.post("/admin/testphase")
def testphase(eingabe: Testphase, _: str = Depends(admin_zugang)) -> dict:
    """Nimmt ein Konto (email) oder alle Konten einer Firma (firma) in die Testphase oder heraus."""
    if bool(eingabe.email) == bool(eingabe.firma):
        raise HTTPException(422, "Entweder eine Mail-Adresse oder eine Firma")
    return {"konten": len(ablage.setze_testphase(eingabe.email, eingabe.firma, eingabe.an)), "an": eingabe.an}
