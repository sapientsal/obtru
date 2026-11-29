"""Die Adresse des Agenten-Tabs: wer gerade was tut und was zuletzt geschah."""

from fastapi import APIRouter, Depends

from server.agenten import ablage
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
