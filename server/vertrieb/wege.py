"""Die Adressen des Bereichs Vertrieb."""

from fastapi import APIRouter, Depends, HTTPException

from server.kern.tuer import aktuelles_konto, demo_anmeldung, grenze_erreicht
from server.vertrieb import ablage, erfassen, probe

router = APIRouter(prefix="/vertrieb")


@router.get("/kennzahlen")
def kennzahlen(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Je Kennzahl der neueste Wert, mit dem Tag, für den er gilt, und wann er gelesen wurde."""
    return {"kennzahlen": ablage.aktuell(konto), "zuletzt_erfasst": ablage.zuletzt_erfasst(konto)}


@router.post("/erfassen")
async def jetzt_erfassen(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Die Kennzahlen jetzt aus dem zuletzt abgeholten Stand ziehen, statt auf den nächsten Lauf zu warten."""
    if grenze_erreicht(konto["firma_id"], "ki_aufrufe"):
        raise HTTPException(402, "Die KI-Aufrufe dieses Monats sind aufgebraucht")
    return await erfassen.erfasse(konto, erzwingen=True)


@router.post("/probe")
async def probe_laufen_lassen(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Prüft das Herausziehen an Texten wie aus dem echten CRM. Nur in der Test-Umgebung."""
    if not demo_anmeldung():
        raise HTTPException(403, "Die Probe gibt es nur in der Test-Umgebung")
    return await probe.pruefe()
