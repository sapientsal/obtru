"""Die Adressen der Aufgaben: lesen, anlegen, ändern, abhaken, löschen, Vorschläge entscheiden."""

from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from server.aufgaben import ablage, hintergrund, probe
from server.gedaechtnis import tuer as gedaechtnis
from server.kern.tuer import aktuelles_konto, demo_anmeldung, protokolliere

router = APIRouter(prefix="/aufgaben")
FELDER = ("id", "titel", "art", "status", "herkunft", "faellig_am", "erledigt_am", "erstellt_am")


class Neu(BaseModel):
    titel: str
    fuer: UUID | None = None
    faellig_am: date | None = None
    art: str = "aufgabe"


class Aenderung(BaseModel):
    titel: str | None = None
    fuer: UUID | None = None
    faellig_am: date | None = None
    erledigt: bool | None = None


class Entscheidung(BaseModel):
    ja: bool


def _zeige(aufgabe: dict, konto: dict) -> dict:
    sicht = {feld: aufgabe[feld] for feld in FELDER}
    sicht["fuer"] = {"id": aufgabe["fuer_konto_id"], "name": aufgabe["fuer_name"], "ich": aufgabe["fuer_konto_id"] == konto["id"]}
    sicht["von"] = None if aufgabe["von_konto_id"] == konto["id"] else aufgabe["von_name"]
    sicht["aenderbar"] = ablage.darf_aendern(konto, aufgabe)
    sicht["abhakbar"] = ablage.darf_abhaken(konto, aufgabe)
    return sicht


def _merke(konto: dict, aktion: str, aufgabe_id, **mehr) -> None:
    protokolliere(konto["firma_id"], "aufgaben", aktion, konto["id"], einzelheiten={"aufgabe": str(aufgabe_id), **mehr})


@router.get("")
def uebersicht(konto: dict = Depends(aktuelles_konto)) -> dict:
    return {
        "aufgaben": [_zeige(aufgabe, konto) for aufgabe in ablage.liste(konto)],
        "personen": ablage.personen(konto),
        "heute": ablage.heute(),
        "sortiert": hintergrund.sortiert(konto["id"]),
    }


@router.post("", status_code=201)
def anlegen(eingabe: Neu, konto: dict = Depends(aktuelles_konto)) -> dict:
    try:
        nummer = ablage.lege_an(konto, eingabe.titel, eingabe.fuer, eingabe.faellig_am, eingabe.art)
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None
    if nummer is None:
        raise HTTPException(409, "Es sind schon sehr viele Aufgaben offen. Erledige oder lösche erst welche.")
    _merke(konto, "angelegt", nummer, titel=eingabe.titel[:120])
    return {"id": nummer}


@router.patch("/{aufgabe_id}")
def aendern(aufgabe_id: UUID, eingabe: Aenderung, konto: dict = Depends(aktuelles_konto)) -> dict:
    gesetzt = eingabe.model_dump(include=eingabe.model_fields_set)
    erledigt = gesetzt.pop("erledigt", None)
    if gesetzt.get("titel", "") is None or gesetzt.get("fuer", "") is None:
        raise HTTPException(422, "Titel und Person dürfen nicht leer sein")
    try:
        if gesetzt and not ablage.aendere(konto, aufgabe_id, gesetzt):
            raise HTTPException(404, "Diese Aufgabe gibt es nicht oder du darfst sie nicht ändern")
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None
    if erledigt is not None and not ablage.setze_erledigt(konto, aufgabe_id, erledigt):
        raise HTTPException(404, "Diese Aufgabe gibt es nicht oder du darfst sie nicht abhaken")
    if gesetzt:
        _merke(konto, "geaendert", aufgabe_id)
    if erledigt is not None:
        _merke(konto, "erledigt" if erledigt else "wieder_offen", aufgabe_id)
    return {"status": "geaendert"}


@router.delete("/{aufgabe_id}")
def loeschen(aufgabe_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    if not ablage.loesche(konto, aufgabe_id):
        raise HTTPException(404, "Diese Aufgabe gibt es nicht oder du darfst sie nicht löschen")
    _merke(konto, "geloescht", aufgabe_id)
    return {"status": "geloescht"}


@router.post("/{aufgabe_id}/entscheiden")
def entscheiden(aufgabe_id: UUID, eingabe: Entscheidung, konto: dict = Depends(aktuelles_konto)) -> dict:
    vorschlag = ablage.entscheide(konto, aufgabe_id, eingabe.ja)
    if vorschlag is None:
        raise HTTPException(404, "Diesen Vorschlag gibt es nicht, oder er gehört nicht dir")
    _merke(konto, "vorschlag_angenommen" if eingabe.ja else "vorschlag_abgelehnt", aufgabe_id, titel=vorschlag["titel"][:120])
    if not eingabe.ja:
        gedaechtnis.merke_korrektur(konto, "aufgabe", "abgelehnt", worum=f"Vorgeschlagene Aufgabe „{vorschlag['titel']}“ abgelehnt")
    return {"status": "offen" if eingabe.ja else "verworfen"}


@router.post("/probe")
async def probe_laufen_lassen(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Prüft an Beispielgesprächen, ob das Erkennen richtig sortiert. Nur in der Test-Umgebung."""
    if not demo_anmeldung():
        raise HTTPException(403, "Die Probe gibt es nur in der Test-Umgebung")
    return await probe.pruefe_alle()
