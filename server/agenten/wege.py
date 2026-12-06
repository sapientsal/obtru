"""Die Adresse des Agenten-Tabs: wer gerade was tut und was zuletzt geschah."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from server.agenten import ablage, stopp
from server.agenten.lauf import AGENTEN
from server.kern.tuer import aktuelles_konto

router = APIRouter(prefix="/agenten")
JE_AGENT = 8


@router.get("")
def uebersicht(konto: dict = Depends(aktuelles_konto)) -> dict:
    laeufe = ablage.laeufe(konto)
    heute = ablage.heute(konto)
    agenten = []
    for agent, (name, beschreibung) in AGENTEN.items():
        eigene = [l for l in laeufe if l["agent"] == agent]
        agenten.append({"id": agent, "name": name, "beschreibung": beschreibung,
                        "laeuft": [l for l in eigene if l["status"] == "laeuft"],
                        "zuletzt": [l for l in eigene if l["status"] != "laeuft"][:JE_AGENT],
                        "heute": heute.get(agent, {"fertig": 0, "fehler": 0})})
    plaene = ablage.plaene(konto)
    return {"agenten": agenten, "plaene": plaene,
            "arbeitet": any(a["laeuft"] for a in agenten) or any(p["status"] == "laeuft" for p in plaene)}


@router.post("/stopp")
def alle_stoppen(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Hält alle eigenen Läufe an."""
    return {"gestoppt": stopp.stoppe_alle(konto)}


@router.post("/laeufe/{lauf_id}/stopp")
def stoppen(lauf_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Hält einen Lauf an. Beim Senden nach der aktuellen Mail; der Rest geht zurück auf Entwurf."""
    if not stopp.stoppe(konto, lauf_id):
        raise HTTPException(404, "Dieser Lauf läuft nicht mehr")
    return {"gestoppt": 1}
