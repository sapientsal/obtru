"""Die Adressen der Angebotslisten: ansehen, hochladen, aus Gmail abrufen, einstellen, löschen."""

import asyncio
import re
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel

from server.anbindungen import tuer as anbindungen
from server.angebote import ablage, abholen, entwerfen, haendler, kennzahlen, marktpreis, wege_mails, zuordnen
from server.kern.tuer import aktuelles_konto, protokolliere

router = APIRouter(prefix="/angebote")
router.include_router(wege_mails.router)          # vor „/{listen_id}“, sonst hielte FastAPI „mails“ für eine Listen-Nummer
_laufend: set = set()
EMAIL = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")


@router.get("")
def uebersicht(konto: dict = Depends(aktuelles_konto)) -> dict:
    return {"listen": ablage.liste(konto), "einstellungen": ablage.einstellungen(konto),
            "gmail": anbindungen.gmail_zugang(konto) is not None}


@router.put("", status_code=201)
async def hochladen(name: str, request: Request, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Eine Liste hochladen, roh im Körper der Anfrage, der Dateiname als Angabe in der Adresse."""
    if not name.lower().endswith(abholen.ENDUNGEN):
        raise HTTPException(422, "Bitte eine Excel-Datei (.xlsx) oder CSV-Datei hochladen")
    try:
        nummer = await asyncio.to_thread(abholen.nimm_auf, konto, name, await request.body(), "hochgeladen")
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None
    if nummer is None:
        raise HTTPException(409, "Diese Datei ist schon hochgeladen")
    wege_mails._im_hintergrund(entwerfen.erstelle_still(konto))     # passende Händler bekommen gleich ihren Entwurf
    return {"id": nummer}


@router.post("/abrufen")
async def abrufen(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Jetzt in Gmail nach neuen Listen schauen, statt auf den nächsten Lauf zu warten."""
    ergebnis = await abholen.hole_ab(konto, sichtbar=True)
    if ergebnis["status"] == "kein_gmail":
        raise HTTPException(409, "Gmail ist nicht verbunden. Das geht unter Anbindungen.")
    if ergebnis["status"] == "kein_absender":
        raise HTTPException(409, "Trag erst ein, von wem die Listen per Mail kommen")
    if ergebnis["status"] == "fehler":
        raise HTTPException(502, ergebnis["fehler"])
    return ergebnis


class Einstellungen(BaseModel):
    listen_von: str


@router.put("/einstellungen")
def einstellen(eingabe: Einstellungen, konto: dict = Depends(aktuelles_konto)) -> dict:
    von = eingabe.listen_von.strip().lower()
    if not von or " " in von or '"' in von or len(von) > 120:
        raise HTTPException(422, "Bitte eine Adresse oder Domain eintragen, zum Beispiel lieferant.de")
    ablage.setze_einstellungen(konto, von)
    protokolliere(konto["firma_id"], "angebote", "einstellungen", konto["id"], einzelheiten={"listen_von": von})
    return ablage.einstellungen(konto)


@router.get("/haendler")
def haendler_uebersicht(konto: dict = Depends(aktuelles_konto)) -> dict:
    return {"haendler": ablage.haendler(konto), "stand": haendler.stand(konto), "einstellungen": ablage.einstellungen(konto)}


class Haendlerquelle(BaseModel):
    haendler_ansicht: str = ""
    haendler_adresse: str = ""
    crm_bcc: str = ""
    unterschrift: str | None = None


@router.put("/haendler/einstellungen")
def haendler_einstellen(eingabe: Haendlerquelle, konto: dict = Depends(aktuelles_konto)) -> dict:
    ansicht, adresse, bcc = eingabe.haendler_ansicht.strip(), eingabe.haendler_adresse.strip(), eingabe.crm_bcc.strip().lower()
    if len(ansicht) > 120:
        raise HTTPException(422, "Der Name der Ansicht ist zu lang")
    if adresse and (not adresse.startswith("https://") or len(adresse) > 1000):
        raise HTTPException(422, "Die Adresse der Seite beginnt mit https://")
    if bcc and not EMAIL.match(bcc):
        raise HTTPException(422, "Die BCC-Adresse sieht nicht wie eine E-Mail-Adresse aus, etwa 1234567@bcc.hubspot.com")
    if eingabe.unterschrift is not None and len(eingabe.unterschrift) > 500:
        raise HTTPException(422, "Die Unterschrift ist zu lang")
    unterschrift = eingabe.unterschrift.strip() if eingabe.unterschrift is not None else None
    ablage.setze_einstellungen(konto, haendler_ansicht=ansicht, haendler_adresse=adresse, crm_bcc=bcc, unterschrift=unterschrift)
    protokolliere(konto["firma_id"], "angebote", "haendler_einstellungen", konto["id"],
                  einzelheiten={"ansicht": ansicht, "eigene_adresse": bool(adresse), "bcc": bool(bcc)})
    return ablage.einstellungen(konto)


@router.post("/haendler/lesen", status_code=202)
async def haendler_lesen(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Die Händler jetzt neu lesen. Das dauert einige Minuten; den Fortschritt zeigt GET /angebote/haendler."""
    einstellung = ablage.einstellungen(konto)
    if not einstellung["haendler_ansicht"] and not einstellung["haendler_adresse"]:
        raise HTTPException(409, "Trag erst ein, in welcher Ansicht die Händler stehen")
    if (haendler.stand(konto) or {}).get("zustand") == "laeuft":
        return {"status": "laeuft_schon"}
    aufgabe = asyncio.get_running_loop().create_task(haendler.lies(konto))
    _laufend.add(aufgabe)
    aufgabe.add_done_callback(_laufend.discard)
    return {"status": "laeuft"}


def _liste(konto: dict, listen_id: UUID) -> dict:
    gefunden = ablage.hole(konto, listen_id)
    if gefunden is None:
        raise HTTPException(404, "Diese Liste gibt es nicht")
    return gefunden


@router.get("/kennzahlen")
def kennzahlen_der_woche(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Für die Kacheln auf der Übersicht: Listen, gesendete Mails, Antworten und interessierte Händler der letzten sieben Tage."""
    return kennzahlen.woche(konto)


@router.get("/{listen_id}")
def ansehen(listen_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    return {k: v for k, v in _liste(konto, listen_id).items() if k != "daten"}


@router.post("/{listen_id}/marktpreise", status_code=202)
async def marktpreise_pruefen(listen_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Vergleicht die Preise der Liste mit vergleichbaren Inseraten im Internet. Läuft einige Minuten im Hintergrund."""
    _liste(konto, listen_id)
    laufend = marktpreis.letzter(konto, listen_id)
    if laufend and laufend["status"] == "laeuft":
        raise HTTPException(409, "Der Vergleich für diese Liste läuft schon")
    marktpreis.starte(konto, listen_id)
    protokolliere(konto["firma_id"], "angebote", "marktpreis_gestartet", konto["id"], einzelheiten={"liste": str(listen_id)})
    return {"status": "laeuft"}


@router.get("/{listen_id}/marktpreise")
def marktpreise(listen_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Der letzte Vergleich dieser Liste mit dem Markt, oder leer."""
    _liste(konto, listen_id)
    return marktpreis.letzter(konto, listen_id) or {}


@router.get("/{listen_id}/haendler")
def passende_haendler(listen_id: UUID, konto: dict = Depends(aktuelles_konto)) -> list[dict]:
    """Welche Händler zu dieser Liste passen, und warum."""
    _liste(konto, listen_id)
    return zuordnen.passende(konto, listen_id)


@router.post("/{listen_id}/zuordnen")
def neu_zuordnen(listen_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Die Liste neu den Händlern zuordnen, etwa nachdem die Händler neu gelesen wurden."""
    _liste(konto, listen_id)
    return {"passende": zuordnen.ordne_liste_zu(konto, listen_id)}


@router.get("/{listen_id}/datei")
def datei(listen_id: UUID, konto: dict = Depends(aktuelles_konto)) -> Response:
    liste = _liste(konto, listen_id)
    return Response(bytes(liste["daten"]), media_type=liste["typ"], headers={
        "Content-Disposition": f"attachment; filename*=UTF-8''{quote(liste['name'])}",
        "Cache-Control": "no-store"})


@router.delete("/{listen_id}")
def loeschen(listen_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    if not ablage.loesche(konto, listen_id):
        raise HTTPException(404, "Diese Liste gibt es nicht")
    protokolliere(konto["firma_id"], "angebote", "liste_geloescht", konto["id"])
    return {"status": "geloescht"}
