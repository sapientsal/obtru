"""Die Adressen der Chrome-Erweiterung: Stand, koppeln, trennen, eine Seite öffnen oder lesen, Aufgaben und Rückfragen,
und die Leitung zur Erweiterung."""

import asyncio
import json
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field

from server.anbieter import tuer as anbieter
from server.erweiterung import ablage, ablaufprobe, adressen, aufgaben, dateien, kopplung, leitung, pruefsatz, regeln, schritte, websites
from server.kern.tuer import Bremse, aktuelles_konto, grenze_erreicht, protokolliere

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


class Aufgabe(BaseModel):
    text: str = Field(min_length=3, max_length=800)
    adresse: str = Field(default="", max_length=2000)


class Antwort(BaseModel):
    wert: str = Field(min_length=1, max_length=500)
    id: str = Field(default="", max_length=60)


class Website(BaseModel):
    bereich: str = Field(min_length=3, max_length=253)
    modus: str


NICHT_GESTARTET = {"laeuft": "Es läuft schon eine Aufgabe im Chrome. Warte, bis sie fertig ist, oder halte sie an.",
                   "getrennt": "Chrome ist gerade nicht verbunden.", "adresse": "Diese Adresse kann ich nicht öffnen."}


def beginne(konto: dict, text: str, adresse: str = "") -> str:
    """Startet eine Aufgabe im Chrome der Person. Gibt '' zurück oder warum nicht (Schlüssel aus NICHT_GESTARTET)."""
    sauber = adressen.bereinige(adresse) if adresse.strip() else None
    if adresse.strip() and sauber is None:
        return "adresse"
    grund = aufgaben.starte(konto, text, sauber)
    return "" if grund == "ergaenzt" else grund      # ein Zusatz zur laufenden Aufgabe ist kein Fehler


@router.get("")
def stand(konto: dict = Depends(aktuelles_konto)) -> dict:
    return {"geraete": ablage.geraete(konto), "verbunden": leitung.verbunden(konto), "wartet": len(ablage.wartende(konto)),
            "aufgabe": aufgaben.stand(konto), "allein": websites.allein(konto)}


@router.post("/aufgabe")
async def aufgabe_starten(eingabe: Aufgabe, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Obtru erledigt etwas auf einer Website: mit Plan, sichtbar, und mit Ja vor allem, was etwas abschickt."""
    grund = beginne(konto, eingabe.text, eingabe.adresse)
    if grund:
        raise HTTPException(422 if grund == "adresse" else 409, NICHT_GESTARTET[grund])
    protokolliere(konto["firma_id"], "erweiterung", "aufgabe", konto["id"], einzelheiten={"woher": "app"})
    return {"aufgabe": aufgaben.stand(konto)}


@router.post("/antwort")
async def antworten(eingabe: Antwort, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Die Person beantwortet die offene Rückfrage: ja, nein, ja_immer oder ihr Text."""
    if not aufgaben.antworte(konto, eingabe.wert, eingabe.id):
        raise HTTPException(409, "Diese Rückfrage ist nicht mehr offen")
    return {"status": "angekommen"}


@router.post("/stopp")
async def stoppen(konto: dict = Depends(aktuelles_konto)) -> dict:
    return {"gestoppt": aufgaben.stoppe(konto)}


@router.put("/websites")
def website_einstellen(eingabe: Website, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Stellt eine Website auf „allein“ (nur Heikles braucht ein Ja) oder zurück auf „fragen“."""
    bereich = adressen.bereich(adressen.bereinige(eingabe.bereich) or "")
    if not bereich or eingabe.modus not in regeln.MODI:
        raise HTTPException(422, "Das geht nicht")
    websites.setze(konto, bereich, eingabe.modus)
    protokolliere(konto["firma_id"], "erweiterung", "website", konto["id"], einzelheiten={"bereich": bereich, "modus": eingabe.modus})
    return {"allein": websites.allein(konto)}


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


LEITUNG = ("inhaber", "fuehrungskraft")


@router.get("/pruefsatz/stand")
def pruefsatz_stand(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Ob der Prüfsatz für den Browser-Agenten gerade läuft, und das letzte Ergebnis. Nur für die Leitung."""
    if konto["rolle"] not in LEITUNG:
        raise HTTPException(403, "Den Prüfsatz sieht nur die Leitung")
    return {**pruefsatz.stand(), "faelle": len(pruefsatz.faelle()), "kategorien": pruefsatz.KATEGORIEN}


@router.post("/pruefsatz")
async def pruefsatz_starten(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Misst an festen Lagen, ob der Browser-Agent den richtigen Schritt wählt. Läuft gegen das echte Modell und zählt auf das
    Kontingent der Firma. Es wird nichts geöffnet und nichts angeklickt."""
    if konto["rolle"] not in LEITUNG:
        raise HTTPException(403, "Den Prüfsatz startet nur die Leitung")
    if grenze_erreicht(konto["firma_id"], "ki_aufrufe"):
        raise HTTPException(429, "Die KI-Aufrufe dieses Monats sind aufgebraucht")
    if not pruefsatz.starte(konto):
        raise HTTPException(409, "Der Prüfsatz läuft gerade schon")
    return pruefsatz.stand()


@router.get("/ablaufprobe/stand")
def ablaufprobe_stand(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Ob der Ablauf-Prüfsatz gerade läuft, und die letzten Ergebnisse je Weg. Nur für die Leitung."""
    if konto["rolle"] not in LEITUNG:
        raise HTTPException(403, "Den Ablauf-Prüfsatz sieht nur die Leitung")
    return ablaufprobe.stand()


@router.post("/ablaufprobe")
async def ablaufprobe_starten(weg: str = "neu", konto: dict = Depends(aktuelles_konto)) -> dict:
    """Lässt ganze Aufgaben auf nachgestellten Websites laufen (weg: neu oder alt). Läuft gegen das echte Modell und zählt auf
    das Kontingent der Firma. Es wird keine echte Website geöffnet."""
    if konto["rolle"] not in LEITUNG:
        raise HTTPException(403, "Den Ablauf-Prüfsatz startet nur die Leitung")
    if grenze_erreicht(konto["firma_id"], "ki_aufrufe"):
        raise HTTPException(429, "Die KI-Aufrufe dieses Monats sind aufgebraucht")
    grund = ablaufprobe.starte(konto, weg)
    if grund:
        raise HTTPException(409, grund)
    return ablaufprobe.stand()


@router.get("/dateien")
def belege(konto: dict = Depends(aktuelles_konto)) -> list[dict]:
    """Die Belege, die Obtru für die Person aus dem Chrome gesichert hat (Entscheidung 046), neueste zuerst."""
    return dateien.liste(konto)


@router.get("/dateien/{datei_id}")
def beleg(datei_id: UUID, konto: dict = Depends(aktuelles_konto)) -> Response:
    datei = dateien.hole(konto, datei_id)
    if datei is None:
        raise HTTPException(404, "Diesen Beleg gibt es nicht (mehr)")
    return Response(bytes(datei["inhalt"]), media_type=datei["typ"],
                    headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(datei['name'])}", "Cache-Control": "no-store"})


@router.delete("/dateien/{datei_id}")
def beleg_loeschen(datei_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    if not dateien.loesche(konto, datei_id):
        raise HTTPException(404, "Diesen Beleg gibt es nicht (mehr)")
    protokolliere(konto["firma_id"], "erweiterung", "beleg_geloescht", konto["id"])
    return {"status": "geloescht"}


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
    """Sieht auf der Seite im Obtru-Tab (oder der genannten Adresse) nach und beantwortet die Frage. Der Seitentext bleibt auf dem Server."""
    adresse = adressen.bereinige(eingabe.adresse) if eingabe.adresse.strip() else None
    if eingabe.adresse.strip() and adresse is None:
        raise HTTPException(422, "Diese Adresse kann ich nicht lesen. Ich öffne nur normale, öffentliche Websites (https).")
    try:
        ergebnis = await schritte.erledige(konto, eingabe.frage, adresse)
    except schritte.GrenzeErreicht as grund:
        raise HTTPException(429, str(grund)) from grund
    except anbieter.AnbieterFehler as grund:
        raise HTTPException(502, "Die Seite ist gelesen, ließ sich aber gerade nicht auswerten. Versuch es gleich noch einmal.") from grund
    if ergebnis["stand"] == "leer":
        return {**ergebnis, "antwort": "Die Seite zeigt keinen lesbaren Text."}
    return ergebnis


async def von_der_leiste(konto: dict, nachricht: dict, sende) -> None:
    """Was die Person in der Seitenleiste der Erweiterung tut: Aufgabe geben, Rückfrage beantworten, anhalten."""
    art = nachricht.get("art")
    if art == "aufgabe":
        text = " ".join(str(nachricht.get("text", "")).split())[:800]
        grund = beginne(konto, text, str(nachricht.get("adresse", ""))[:2000]) if len(text) >= 3 else "kurz"
        if grund:
            await sende({"art": "hinweis", "text": NICHT_GESTARTET.get(grund, "Sag mir bitte genauer, was ich tun soll.")})
        else:
            await asyncio.to_thread(protokolliere, konto["firma_id"], "erweiterung", "aufgabe", konto["id"], einzelheiten={"woher": "leiste"})
    elif art == "antwort":
        if not aufgaben.antworte(konto, str(nachricht.get("wert", "")), str(nachricht.get("id", ""))):
            await sende({"art": "hinweis", "text": "Diese Rückfrage ist nicht mehr offen."})
    elif art == "stopp":
        aufgaben.stoppe(konto)
    elif art == "stand?":
        await sende({"art": "stand", "aufgabe": aufgaben.stand(konto)})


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
        await sende({"art": "stand", "aufgabe": aufgaben.stand(konto)})
        while True:
            nachricht = json.loads(await draht.receive_text())
            if nachricht.get("art") == "ping":
                await sende({"art": "pong"})
            elif "nr" in nachricht:
                ergebnis = nachricht.get("ergebnis")
                leitung.bestaetige(str(nachricht["nr"]), "" if nachricht.get("ok") else str(nachricht.get("fehler") or "Hat nicht geklappt")[:300],
                                   ergebnis if isinstance(ergebnis, dict) else None)
            else:
                await von_der_leiste(konto, nachricht, sende)
    except (WebSocketDisconnect, RuntimeError, ValueError):
        pass
    finally:
        nachholen.cancel()
        leitung.melde_ab(konto["id"], geraet["id"])
