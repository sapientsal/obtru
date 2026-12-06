"""Die Adressen der Werkzeuge: Liste und Aufruf."""

from fastapi import APIRouter, Depends, HTTPException

from server.kern.tuer import aktuelles_konto
from server.werkzeuge import ausfuehrung, verzeichnis

router = APIRouter(prefix="/werkzeuge")


@router.get("")
def liste(konto: dict = Depends(aktuelles_konto)) -> list[dict]:
    return [
        {"name": w.name, "beschreibung": w.beschreibung, "art": w.art, "braucht_freigabe": w.braucht_freigabe}
        for w in verzeichnis.alle()
    ]


@router.post("/{name}")
def aufruf(name: str, eingabe: dict, konto: dict = Depends(aktuelles_konto)) -> dict:
    try:
        return ausfuehrung.rufe_auf(konto, name, eingabe)
    except ausfuehrung.UnbekanntesWerkzeug:
        raise HTTPException(404, "Dieses Werkzeug gibt es nicht") from None
