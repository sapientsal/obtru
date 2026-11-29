"""Die Adressen der Karten: ansehen, Fakten ändern, beenden, vergessen, Vorschläge annehmen."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from server.kern.tuer import aktuelles_konto, protokolliere
from server.kontakte import ablage, quellen

router = APIRouter(prefix="/kontakte")


class Text(BaseModel):
    text: str = Field(min_length=1, max_length=400)


def _karte(konto: dict, karte_id: UUID) -> dict:
    karte = next((k for k in ablage.karten(konto, hoechstens=ablage.HOECHSTENS_KARTEN) if k["id"] == karte_id), None)
    if karte is None:
        raise HTTPException(404, "Diese Karte gibt es nicht")
    return karte


@router.get("")
def uebersicht(suche: str = "", konto: dict = Depends(aktuelles_konto)) -> dict:
    return {"karten": ablage.karten(konto, suche[:100]), "arten": ablage.ARTEN}


@router.get("/{karte_id}")
def ansehen(karte_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    karte = _karte(konto, karte_id)
    return {"karte": karte, "fakten": ablage.fakten(konto, karte_id), "frueher": ablage.fakten(konto, karte_id, frueher=True),
            "aus_bereichen": quellen.zu(konto, karte["name"])}


def _tue(konto: dict, gelungen: bool, aktion: str, fakt_id: UUID) -> dict:
    if not gelungen:
        raise HTTPException(404, "Diesen Eintrag gibt es nicht (mehr)")
    protokolliere(konto["firma_id"], "kontakte", aktion, konto["id"], einzelheiten={"fakt": str(fakt_id)})
    return {"status": aktion}


@router.patch("/fakten/{fakt_id}")
def aendern(fakt_id: UUID, eingabe: Text, konto: dict = Depends(aktuelles_konto)) -> dict:
    return _tue(konto, ablage.aendere_fakt(konto, fakt_id, eingabe.text, "Von dir geändert"), "geaendert", fakt_id)


@router.post("/fakten/{fakt_id}/beenden")
def beenden(fakt_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    return _tue(konto, ablage.beende_fakt(konto, fakt_id), "beendet", fakt_id)


@router.post("/fakten/{fakt_id}/ja")
def ja(fakt_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    return _tue(konto, ablage.bestaetige_vorschlag(konto, fakt_id), "uebernommen", fakt_id)


@router.delete("/fakten/{fakt_id}")
def vergessen(fakt_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    return _tue(konto, ablage.vergiss_fakt(konto, fakt_id), "vergessen", fakt_id)


@router.delete("/{karte_id}")
def karte_vergessen(karte_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    if not ablage.vergiss_karte(konto, karte_id):
        raise HTTPException(404, "Diese Karte gibt es nicht")
    protokolliere(konto["firma_id"], "kontakte", "karte_vergessen", konto["id"])
    return {"status": "vergessen"}
