"""Die Adressen der Lead-Recherche: Profil der Firma, Aufträge mit Suchplan, bestätigen und verwerfen."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from server.kern.tuer import aktuelles_konto, braucht_rolle, protokolliere
from server.leads import ablage, gespraech, quellen

router = APIRouter(prefix="/leads")


class Wunsch(BaseModel):
    text: str = Field(min_length=5, max_length=1000)


class Stufe(BaseModel):
    stufe: str = Field(pattern="^(schnell|gruendlich)$")


class Profil(BaseModel):
    angebot: str = Field(default="", max_length=600)
    zielkunden: str = Field(default="", max_length=600)
    gebiet: str = Field(default="", max_length=300)
    ausschluesse: str = Field(default="", max_length=600)


def fuer_app(satz: str) -> str:
    """Die Sätze sind für den Gesprächskopf geschrieben. Für die App fallen die Regieanweisungen weg."""
    return satz.replace(" Sag das kurz.", "").replace("Frag kurz: ", "").strip()


@router.get("")
def uebersicht(konto: dict = Depends(aktuelles_konto)) -> dict:
    return {"auftraege": ablage.liste(konto), "profil": ablage.profil(konto), **quellen.uebersicht()}


@router.put("/profil")
def profil_aendern(eingabe: Profil, konto: dict = Depends(braucht_rolle("inhaber", "fuehrungskraft"))) -> dict:
    profil = ablage.setze_profil(konto, eingabe.model_dump())
    protokolliere(konto["firma_id"], "leads", "profil_geaendert", konto["id"])
    return profil


@router.post("/auftraege")
async def neuer_auftrag(eingabe: Wunsch, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Ein Auftrag als Text aus der App. Gibt den Suchplan zurück oder, wenn etwas fehlt, die Rückfrage."""
    gesagt: list[str] = []
    eintrag = await gespraech.plane(konto, [eingabe.text], gesagt.append)
    return {"auftrag": eintrag, "meldung": "" if eintrag else fuer_app(gesagt[-1] if gesagt else "")}


@router.post("/auftraege/{auftrag_id}/bestaetigen")
def bestaetigen(auftrag_id: UUID, eingabe: Stufe, konto: dict = Depends(aktuelles_konto)) -> dict:
    eintrag = gespraech.bestaetige(konto, auftrag_id, eingabe.stufe)
    if eintrag is None:
        raise HTTPException(404, "Dieser Suchplan wartet nicht (mehr) auf ein Ja")
    return eintrag


@router.post("/auftraege/{auftrag_id}/verwerfen")
def verwerfen(auftrag_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    if not ablage.verwirf(konto, auftrag_id):
        raise HTTPException(404, "Diesen Suchplan gibt es nicht (mehr)")
    protokolliere(konto["firma_id"], "leads", "suchplan_verworfen", konto["id"], einzelheiten={"auftrag": str(auftrag_id)})
    return {"status": "verworfen"}
