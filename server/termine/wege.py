"""Die Adressen der Termine: Vorschläge ansehen, vor dem Ja ändern, Ja oder Nein, als Datei holen."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field

from server.freigaben import tuer as freigaben
from server.gedaechtnis import tuer as gedaechtnis
from server.kern.tuer import aktuelles_konto, protokolliere
from server.termine import ablage, gespraech, ics, kalender

router = APIRouter(prefix="/termine")


class Aenderung(BaseModel):
    titel: str | None = Field(default=None, min_length=1, max_length=200)
    beginn: datetime | None = None
    ende: datetime | None = None
    ort: str | None = Field(default=None, max_length=200)


def _offen(konto: dict, vorschlag_id: UUID) -> dict:
    vorschlag = ablage.hole(konto, vorschlag_id)
    if vorschlag is None:
        raise HTTPException(404, "Diesen Terminvorschlag gibt es nicht")
    return vorschlag


@router.get("")
def uebersicht(konto: dict = Depends(aktuelles_konto)) -> dict:
    return {"kalender": kalender.welcher(konto), "vorschlaege": [{**v, "wann": gespraech.wann(v)} for v in ablage.liste(konto)]}


@router.put("/{vorschlag_id}")
def aendern(vorschlag_id: UUID, aenderung: Aenderung, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Vor dem Ja ändern, etwa die Uhrzeit. Eine schon beantragte Freigabe wird dabei neu gestellt, damit sie stimmt."""
    alt = _offen(konto, vorschlag_id)
    felder = {k: (v.replace(tzinfo=None, second=0, microsecond=0) if isinstance(v, datetime) else v)
              for k, v in aenderung.model_dump(exclude_none=True).items()}
    if (felder.get("ende") or alt["ende"]) <= (felder.get("beginn") or alt["beginn"]):
        raise HTTPException(422, "Das Ende muss nach dem Beginn liegen")
    neu = ablage.aendere(konto, vorschlag_id, felder)
    if neu is None:
        raise HTTPException(409, "Dieser Vorschlag ist schon erledigt")
    if neu["freigabe_id"]:
        freigaben.entscheide(konto, neu["freigabe_id"], False)
        gespraech.beantrage(konto, neu)
    protokolliere(konto["firma_id"], "termine", "geaendert", konto["id"])
    gedaechtnis.merke_korrektur(konto, "termin", "geaendert", gespraech.wann(alt), gespraech.wann(neu), f"Vorgeschlagener Termin „{alt['titel']}“")
    return {**ablage.hole(konto, vorschlag_id), "wann": gespraech.wann(neu)}


@router.post("/{vorschlag_id}/ja")
def ja(vorschlag_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Das Ja: Obtru trägt den Termin ein. Läuft im Hintergrund-Faden, weil das Werkzeug eine eigene Ereignisschleife braucht."""
    vorschlag = _offen(konto, vorschlag_id)
    if vorschlag["status"] not in ("wartet", "fehler") or vorschlag["kalender"] == "datei":
        raise HTTPException(409, "Dieser Vorschlag ist schon erledigt oder liegt als Datei bereit")
    if vorschlag["status"] == "fehler" or vorschlag["freigabe_id"] is None:       # ein neuer Versuch braucht eine neue Freigabe
        gespraech.beantrage(konto, vorschlag)
        vorschlag = ablage.hole(konto, vorschlag_id)
    ergebnis = freigaben.entscheide(konto, vorschlag["freigabe_id"], True)
    if ergebnis is None:
        raise HTTPException(409, "Die Freigabe ist schon entschieden")
    if ergebnis["status"] != "ausgefuehrt":
        raise HTTPException(502, str((ergebnis.get("ergebnis") or {}).get("fehler") or "Das Eintragen hat nicht geklappt"))
    return {"status": "eingetragen"}


@router.post("/{vorschlag_id}/nein")
def nein(vorschlag_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    vorschlag = _offen(konto, vorschlag_id)
    if vorschlag["status"] not in ("wartet", "fehler"):
        raise HTTPException(409, "Dieser Vorschlag ist schon erledigt")
    if vorschlag["freigabe_id"] and vorschlag["status"] == "wartet":
        freigaben.entscheide(konto, vorschlag["freigabe_id"], False)
    ablage.schliesse_ab(konto, vorschlag_id, "verworfen")
    protokolliere(konto["firma_id"], "termine", "verworfen", konto["id"])
    gedaechtnis.merke_korrektur(konto, "termin", "abgelehnt", gespraech.wann(vorschlag), "",
                                f"Vorschlag „{vorschlag['titel']}“ ({gespraech.WORT[vorschlag['aktion']]}) abgelehnt")
    return {"status": "verworfen"}


@router.get("/{vorschlag_id}/datei")
def als_datei(vorschlag_id: UUID, konto: dict = Depends(aktuelles_konto)) -> Response:
    """Die Kalenderdatei. Wer sie ohne verbundenen Kalender holt, hat den Termin übernommen."""
    vorschlag = _offen(konto, vorschlag_id)
    if vorschlag["aktion"] != "anlegen":
        raise HTTPException(409, "Als Datei gibt es nur neue Termine")
    if vorschlag["kalender"] == "datei" and vorschlag["status"] == "wartet":
        ablage.schliesse_ab(konto, vorschlag_id, "eingetragen")
        protokolliere(konto["firma_id"], "termine", "als_datei", konto["id"])
    return Response(ics.datei(vorschlag), media_type="text/calendar; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="termin-{vorschlag["beginn"]:%Y-%m-%d}.ics"'})
