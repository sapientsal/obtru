"""Die Adressen der Admin-Seite.

Vorläufig kommt man nur über den Knopf bei den Testkonten hinein, also nur,
wenn DEMO_ANMELDUNG eingeschaltet ist. Passwort oder PIN folgen später.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from server.kern import admin, einladungen, kostenbericht, protokoll
from server.kern.einstellungen import demo_anmeldung
from server.kern.zugang import schluessel_aus_kopf

router = APIRouter()


class StatusEingabe(BaseModel):
    status: str


def admin_zugang(schluessel: str = Depends(schluessel_aus_kopf)) -> str:
    if not admin.ist_admin(schluessel):
        raise HTTPException(401, "Nicht als Admin angemeldet")
    return schluessel


@router.post("/demo/admin-anmelden")
def demo_admin_anmelden() -> dict:
    if not demo_anmeldung():
        raise HTTPException(404, "Nicht gefunden")
    return {"schluessel": admin.eroeffne_sitzung()}


@router.post("/admin/abmelden")
def abmelden(schluessel: str = Depends(admin_zugang)) -> dict:
    admin.beende_sitzung(schluessel)
    return {"status": "abgemeldet"}


@router.get("/admin/firmen")
def firmen(_: str = Depends(admin_zugang)) -> list[dict]:
    return admin.firmen_uebersicht()


@router.get("/admin/kosten")
def kosten(_: str = Depends(admin_zugang)) -> dict:
    """Kostenrechnung pro Nutzer für den laufenden Monat."""
    return kostenbericht.bericht()


@router.post("/admin/firmen/{firma_id}/status")
def status_setzen(firma_id: UUID, eingabe: StatusEingabe, _: str = Depends(admin_zugang)) -> dict:
    try:
        gefunden = admin.setze_status(firma_id, eingabe.status)
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None
    if not gefunden:
        raise HTTPException(404, "Diese Firma gibt es nicht")
    return {"status": eingabe.status}


class Grenzen(BaseModel):
    sprachminuten: int | None = None       # leer: keine Grenze
    ki_aufrufe: int | None = None
    kosten_cent: int | None = None


@router.post("/admin/firmen/{firma_id}/grenzen")
def grenzen_setzen(firma_id: UUID, eingabe: Grenzen, _: str = Depends(admin_zugang)) -> dict:
    """Wie viel eine Firma im Monat verbrauchen darf. Gilt sofort; der Verbrauch des laufenden Monats bleibt stehen."""
    try:
        gefunden = admin.setze_grenzen(firma_id, eingabe.model_dump())
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None
    if not gefunden:
        raise HTTPException(404, "Diese Firma gibt es nicht")
    protokoll.protokolliere(firma_id, "kern", "grenzen_geaendert", None, einzelheiten=eingabe.model_dump())
    return eingabe.model_dump()


class Einladung(BaseModel):
    firma: str
    name: str
    email: str


@router.post("/admin/einladungen", status_code=201)
def einladen(eingabe: Einladung, _: str = Depends(admin_zugang)) -> dict:
    """Legt eine Testfirma mit echtem Konto an. Den Link schickt der Admin der Person; sie legt damit ihr Passwort fest."""
    try:
        ergebnis = einladungen.lade_ein(eingabe.firma, eingabe.name, eingabe.email)
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None
    return {"schluessel": ergebnis["schluessel"], "gueltig_tage": einladungen.GUELTIG_TAGE}


@router.post("/admin/firmen/{firma_id}/uebergeben", status_code=201)
def uebergeben(firma_id: UUID, eingabe: Einladung, _: str = Depends(admin_zugang)) -> dict:
    """Aus einer Testfirma wird eine echte: Das Inhaber-Konto mit allen Daten geht an die Person, sie legt ihr Passwort selbst fest."""
    try:
        ergebnis = einladungen.uebergib(firma_id, eingabe.name, eingabe.email, eingabe.firma)
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None
    except LookupError as fehler:
        raise HTTPException(404, str(fehler)) from None
    protokoll.protokolliere(firma_id, "kern", "testfirma_uebergeben", ergebnis["konto_id"])
    return {"schluessel": ergebnis["schluessel"], "gueltig_tage": einladungen.GUELTIG_TAGE}
