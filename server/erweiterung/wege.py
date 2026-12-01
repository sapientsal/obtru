"""Die Adressen der Chrome-Erweiterung: Stand, koppeln, trennen, eine Seite öffnen oder lesen und die Leitung zur Erweiterung."""

import asyncio
import json
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field

from server.anbieter import tuer as anbieter
from server.erweiterung import ablage, adressen, kopplung, leitung, lesen
from server.kern.tuer import Bremse, aktuelles_konto, protokolliere

router = APIRouter(prefix="/erweiterung")
koppel_bremse = Bremse()                 # gegen das Raten von Codes
ANMELDEN_SEKUNDEN = 10


class Koppeln(BaseModel):
    code: str = Field(min_length=10, max_length=200)
    name: str = Field(default="Chrome", max_length=80)


class Seite(BaseModel):
    adresse: str = Field(min_length=3, max_length=2000)


class Lesen(BaseModel):
    adresse: str = Field(default="", max_length=2000)
    frage: str = Field(default="Was steht auf der Seite?", min_length=1, max_length=500)


@router.get("")
def stand(konto: dict = Depends(aktuelles_konto)) -> dict:
    return {"geraete": ablage.geraete(konto), "verbunden": leitung.verbunden(konto), "wartet": len(ablage.wartende(konto))}


@router.post("/kopplung")
def kopplung_beginnen(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Die angemeldete App holt einen Code für die Erweiterung. Er gilt zwei Minuten und nur einmal."""
    return {"code": kopplung.neuer_code(konto), "gilt_sekunden": kopplung.GILT_SEKUNDEN}


@router.post("/koppeln")
def koppeln(eingabe: Koppeln, anfrage: Request) -> dict:
    """Die Erweiterung tauscht den Code gegen ihren eigenen Schlüssel. Ohne Anmeldung: Der Code ist der Ausweis."""
    wer = anfrage.client.host if anfrage.client else "unbekannt"
    if koppel_bremse.gesperrt(wer):
        raise HTTPException(429, "Zu viele Fehlversuche. Bitte in 15 Minuten noch einmal versuchen.")
    konto = kopplung.loese_ein(eingabe.code)
    if konto is None:
        koppel_bremse.fehlversuch(wer)
        raise HTTPException(401, "Dieser Code gilt nicht (mehr). Tipp in Obtru noch einmal auf „Chrome verbinden“.")
    schluessel = ablage.kopple(konto, eingabe.name)
    protokolliere(konto["firma_id"], "erweiterung", "gekoppelt", konto["id"], einzelheiten={"name": eingabe.name[:80]})
    return {"schluessel": schluessel}


@router.delete("/geraete/{geraet_id}")
def trennen(geraet_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    if not ablage.trenne(konto, geraet_id):
        raise HTTPException(404, "Diesen Browser gibt es nicht (mehr)")
    protokolliere(konto["firma_id"], "erweiterung", "getrennt", konto["id"])
    return {"status": "getrennt"}


@router.post("/oeffnen")
async def oeffnen(eingabe: Seite, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Öffnet eine Seite im gekoppelten Chrome (oder legt sie hin, bis Chrome offen ist)."""
    adresse = adressen.bereinige(eingabe.adresse)
    if adresse is None:
        raise HTTPException(422, "Diese Adresse kann ich nicht öffnen. Ich öffne nur normale, öffentliche Websites (https).")
    if not await asyncio.to_thread(ablage.geraete, konto):
        raise HTTPException(409, "Es ist noch kein Chrome verbunden")
    return {"stand": await leitung.oeffne(konto, adresse), "adresse": adresse}


@router.post("/lesen")
async def lesen_lassen(eingabe: Lesen, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Liest die Seite im Obtru-Tab (oder die genannte Adresse) und beantwortet die Frage daraus. Der Seitentext bleibt auf dem Server."""
    adresse = adressen.bereinige(eingabe.adresse) if eingabe.adresse.strip() else None
    if eingabe.adresse.strip() and adresse is None:
        raise HTTPException(422, "Diese Adresse kann ich nicht lesen. Ich öffne nur normale, öffentliche Websites (https).")
    gelesen = await lesen.hole(konto, adresse)
    if gelesen["stand"] != "gelesen":
        return {"stand": gelesen["stand"]}
    seite = gelesen["seite"]
    kopf = {"stand": "gelesen", "adresse": seite["adresse"], "titel": seite["titel"], "zeichen": len(seite["text"])}
    if not seite["text"]:
        return {**kopf, "antwort": "Die Seite zeigt keinen lesbaren Text.", "steht_auf_der_seite": False}
    try:
        return {**kopf, **await lesen.beantworte(konto, eingabe.frage, seite)}
    except lesen.GrenzeErreicht as grund:
        raise HTTPException(429, str(grund)) from grund
    except anbieter.AnbieterFehler as grund:
        raise HTTPException(502, "Die Seite ist gelesen, ließ sich aber gerade nicht auswerten. Versuch es gleich noch einmal.") from grund


@router.websocket("/leitung")
async def leitung_zur_erweiterung(draht: WebSocket) -> None:
    """Die offene Verbindung der Erweiterung. Erste Nachricht: ihr Schlüssel. Danach schickt der Server Aufträge, sie bestätigt."""
    await draht.accept()
    try:
        erste = json.loads(await asyncio.wait_for(draht.receive_text(), timeout=ANMELDEN_SEKUNDEN))
        geraet = await asyncio.to_thread(ablage.geraet_zu, str(erste.get("schluessel", "")))
    except Exception:
        geraet = None
    if geraet is None:
        return await draht.close(code=4401)
    konto = {"id": geraet["konto_id"], "firma_id": geraet["firma_id"]}

    async def sende(auftrag: dict) -> None:
        await draht.send_text(json.dumps(auftrag, ensure_ascii=False))

    leitung.melde_an(konto["id"], geraet["id"], sende)
    nachholen = asyncio.create_task(leitung.hole_nach(konto))
    try:
        await sende({"art": "bereit"})
        while True:
            nachricht = json.loads(await draht.receive_text())
            if nachricht.get("art") == "ping":
                await sende({"art": "pong"})
            elif "nr" in nachricht:
                ergebnis = nachricht.get("ergebnis")
                leitung.bestaetige(str(nachricht["nr"]), "" if nachricht.get("ok") else str(nachricht.get("fehler") or "Hat nicht geklappt")[:300],
                                   ergebnis if isinstance(ergebnis, dict) else None)
    except (WebSocketDisconnect, RuntimeError, ValueError):
        pass
    finally:
        nachholen.cancel()
        leitung.melde_ab(konto["id"], geraet["id"])
