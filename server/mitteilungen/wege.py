"""Die Adressen der Mitteilungen: Gerät anmelden und abmelden, Einstellungen, Probe, was zuletzt kam."""

import asyncio

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from server.kern.tuer import aktuelles_konto, protokolliere
from server.mitteilungen import ablage, melden, schluessel

router = APIRouter(prefix="/mitteilungen")
ARTEN = {"briefing": "Dein Briefing am Morgen", "braucht_dich": "Wenn etwas dein Ja braucht",
         "antworten": "Antworten und Interesse", "fehler": "Wenn etwas schiefgeht"}


class Abo(BaseModel):
    endpunkt: str = Field(min_length=10, max_length=1000, pattern=r"^https://")
    p256dh: str = Field(min_length=20, max_length=200)
    auth: str = Field(min_length=10, max_length=100)
    geraet: str = Field(default="", max_length=200)


class Wahl(BaseModel):
    aus: list[str] = []
    ruhe_ab: int = Field(default=21, ge=0, le=23)
    ruhe_bis: int = Field(default=7, ge=0, le=23)


@router.get("")
def uebersicht(konto: dict = Depends(aktuelles_konto)) -> dict:
    try:
        oeffentlich = schluessel.paar()[1]
    except schluessel.OhneTresor:
        oeffentlich = None
    return {"schluessel": oeffentlich, "arten": ARTEN, "einstellungen": ablage.einstellungen(konto),
            "geraete": [{"geraet": a["geraet"], "endpunkt": a["endpunkt"], "zuletzt_am": a["zuletzt_am"]} for a in ablage.abos(konto)],
            "letzte": ablage.letzte(konto)}


@router.post("/abo", status_code=201)
def anmelden(abo: Abo, konto: dict = Depends(aktuelles_konto)) -> dict:
    ablage.speichere_abo(konto, abo.endpunkt, abo.p256dh, abo.auth, abo.geraet)
    protokolliere(konto["firma_id"], "mitteilungen", "geraet_angemeldet", konto["id"], einzelheiten={"geraet": abo.geraet})
    return {"status": "angemeldet"}


@router.post("/abo/weg")
def abmelden(abo: Abo, konto: dict = Depends(aktuelles_konto)) -> dict:
    if not ablage.loesche_abo(konto, abo.endpunkt):
        raise HTTPException(404, "Dieses Gerät ist nicht angemeldet")
    protokolliere(konto["firma_id"], "mitteilungen", "geraet_abgemeldet", konto["id"])
    return {"status": "abgemeldet"}


@router.put("/einstellungen")
def einstellen(wahl: Wahl, konto: dict = Depends(aktuelles_konto)) -> dict:
    neu = ablage.setze_einstellungen(konto, wahl.aus, wahl.ruhe_ab, wahl.ruhe_bis)
    protokolliere(konto["firma_id"], "mitteilungen", "einstellungen", konto["id"], einzelheiten=neu)
    return neu


@router.post("/probe")
async def probe(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Schickt sofort eine Probe an alle Geräte der Person, auch in der Ruhezeit."""
    status = await asyncio.to_thread(melden.melde, konto, "probe", "Obtru meldet sich", "So sehen Mitteilungen von Obtru aus.", "heute",
                                     f"probe:{asyncio.get_running_loop().time()}")
    if status == "ohne_geraet":
        raise HTTPException(409, "Auf diesem Konto ist noch kein Gerät angemeldet")
    return {"status": status}
