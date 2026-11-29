"""Die Adressen der Meetings: ansehen, nacherzählen, Punkte ändern, freigeben, löschen."""

from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, WebSocket
from pydantic import BaseModel

from server.anbieter import tuer as anbieter
from server.archiv import tuer as archiv
from server.aufgaben import tuer as aufgaben
from server.kern.tuer import aktuelles_konto, demo_anmeldung, grenze_erreicht, konto_aus_schluessel, protokolliere
from server.meetings import ablage, freigabe, hintergrund, mithoeren, probe, quellen, stimmprobe

router = APIRouter(prefix="/meetings")
MAX_TEXT = 20_000


class Nacherzaehlt(BaseModel):
    text: str


class Stimme(BaseModel):
    stimme: str
    name: str = ""
    person: UUID | None = None


class PunktAenderung(BaseModel):
    text: str | None = None
    fuer: UUID | None = None
    faellig_am: date | None = None


def _zeige_punkt(punkt: dict, konto: dict) -> dict:
    fuer = punkt["fuer_konto_id"]
    return {
        "id": punkt["id"], "art": punkt["art"], "text": punkt["text"], "faellig_am": punkt["faellig_am"],
        "fuer": {"id": fuer, "name": punkt["person"], "ich": fuer == konto["id"]} if fuer else None,
        "fuer_name": punkt["fuer_name"],
    }


def _merke(konto: dict, aktion: str, meeting_id, **mehr) -> None:
    protokolliere(konto["firma_id"], "meetings", aktion, konto["id"], einzelheiten={"meeting": str(meeting_id), **mehr})


@router.get("")
def uebersicht(konto: dict = Depends(aktuelles_konto)) -> dict:
    meetings = [{**meeting, "schritt": hintergrund.schritt(meeting["id"])} for meeting in ablage.liste(konto)]
    return {"meetings": meetings, "personen": aufgaben.personen(konto), "heute": aufgaben.heute(),
            "quellen": quellen.erlaubte(konto["firma_id"])}


@router.get("/{meeting_id}")
def ansehen(meeting_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    meeting = ablage.hole(konto, meeting_id)
    if meeting is None:
        raise HTTPException(404, "Dieses Meeting gibt es nicht")
    return {**meeting, "schritt": hintergrund.schritt(meeting_id),
            "punkte": [_zeige_punkt(punkt, konto) for punkt in meeting["punkte"]]}


@router.post("/nacherzaehlen", status_code=201)
async def nacherzaehlen(eingabe: Nacherzaehlt, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Ein getippter Bericht über ein Meeting. Er läuft in dieselbe Sortierung wie ein gesprochener."""
    text = eingabe.text.strip()
    if not text or len(text) > MAX_TEXT:
        raise HTTPException(422, f"Der Bericht braucht 1 bis {MAX_TEXT} Zeichen")
    meeting_id = ablage.lege_an(konto, "nacherzaehlt", [{"wer": konto["name"], "text": text}])
    _merke(konto, "nacherzaehlt", meeting_id)
    hintergrund.starte_sortieren(konto, meeting_id)
    return {"id": meeting_id}


@router.patch("/{meeting_id}/punkte/{punkt_id}")
def punkt_aendern(meeting_id: UUID, punkt_id: UUID, eingabe: PunktAenderung, konto: dict = Depends(aktuelles_konto)) -> dict:
    gesetzt = eingabe.model_dump(include=eingabe.model_fields_set)
    try:
        if not ablage.aendere_punkt(konto, meeting_id, punkt_id, gesetzt):
            raise HTTPException(404, "Diesen Punkt gibt es nicht, oder das Meeting ist schon freigegeben")
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None
    return {"status": "geaendert"}


@router.delete("/{meeting_id}/punkte/{punkt_id}")
def punkt_loeschen(meeting_id: UUID, punkt_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    if not ablage.loesche_punkt(konto, meeting_id, punkt_id):
        raise HTTPException(404, "Diesen Punkt gibt es nicht, oder das Meeting ist schon freigegeben")
    return {"status": "geloescht"}


@router.post("/{meeting_id}/freigeben")
def freigeben(meeting_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    zaehler = freigabe.gib_frei(konto, meeting_id)
    if zaehler is None:
        raise HTTPException(404, "Dieses Meeting gibt es nicht, oder es liegt nicht zur Freigabe bereit")
    _merke(konto, "meeting_freigegeben", meeting_id, uebernommen=zaehler)
    return {"status": "freigegeben", "uebernommen": zaehler}


@router.post("/{meeting_id}/nochmal")
async def nochmal(meeting_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Nach einem Fehler oder einem unterbrochenen Sortieren: die gespeicherte Mitschrift noch einmal sortieren."""
    unterbrochen = hintergrund.schritt(meeting_id) is None and ablage.setze_status(konto, meeting_id, "wird_sortiert", nur_von="wird_sortiert")
    if not unterbrochen and not ablage.setze_status(konto, meeting_id, "wird_sortiert", nur_von="fehler"):
        raise HTTPException(404, "Dieses Meeting gibt es nicht, oder es muss nicht neu sortiert werden")
    hintergrund.starte_sortieren(konto, meeting_id)
    return {"status": "wird_sortiert"}


@router.post("/{meeting_id}/stimme")
def stimme_benennen(meeting_id: UUID, eingabe: Stimme, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Aus „Stimme 2“ wird ein Name oder eine Person der Firma."""
    try:
        if not ablage.benenne_stimme(konto, meeting_id, eingabe.stimme, eingabe.name, eingabe.person):
            raise HTTPException(404, "Dieses Meeting gibt es nicht")
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None
    return {"status": "benannt"}


@router.post("/{meeting_id}/abschliessen")
async def abschliessen(meeting_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Für ein Meeting, dessen Verbindung abgerissen ist: mit der gesicherten Mitschrift sortieren."""
    if not ablage.setze_status(konto, meeting_id, "wird_sortiert", nur_von="laeuft"):
        raise HTTPException(404, "Dieses Meeting gibt es nicht, oder es läuft nicht mehr")
    hintergrund.starte_sortieren(konto, meeting_id)
    return {"status": "wird_sortiert"}


@router.websocket("/mithoeren")
async def mithoeren_verbindung(leitung: WebSocket) -> None:
    await leitung.accept()
    await mithoeren.bediene(leitung, konto_aus_schluessel, grenze_erreicht)


@router.delete("/{meeting_id}")
def loeschen(meeting_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    if not ablage.loesche(konto, meeting_id):
        raise HTTPException(404, "Dieses Meeting gibt es nicht")
    archiv.loesche_bezug(konto, meeting_id)
    _merke(konto, "meeting_geloescht", meeting_id)
    return {"status": "geloescht"}


@router.post("/probe")
async def probe_laufen_lassen(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Prüft an Beispiel-Meetings, ob das Sortieren stimmt. Nur in der Test-Umgebung."""
    if not demo_anmeldung():
        raise HTTPException(403, "Die Probe gibt es nur in der Test-Umgebung")
    return await probe.pruefe_alle()


@router.post("/stimmprobe")
async def stimmprobe_laufen_lassen(tempo: float = 1.0, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Misst mit künstlichen Stimmen, wie gut der Mitschreiber Stimmen trennt. Nur in der Test-Umgebung."""
    if not demo_anmeldung():
        raise HTTPException(403, "Die Probe gibt es nur in der Test-Umgebung")
    try:
        return await stimmprobe.pruefe(min(max(tempo, 0.5), 10.0))
    except anbieter.AnbieterFehler as fehler:
        raise HTTPException(502, str(fehler)) from None
