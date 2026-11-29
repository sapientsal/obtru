"""Die Adressen des Gedächtnisses: lesen, ändern, löschen, Vorschläge entscheiden."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from server.gedaechtnis import ablage, hintergrund, kennenlernen, probe
from server.gedaechtnis.arten import FIRMA, ICH
from server.kern.tuer import aktuelles_konto, demo_anmeldung, protokolliere

router = APIRouter(prefix="/gedaechtnis")
FELDER = ("id", "art", "text", "begruendung", "herkunft", "status", "erstellt_am", "geaendert_am", "gilt_seit", "galt_bis",
          "bestaetigt_am", "quelle")


class TextEingabe(BaseModel):
    text: str


class Entscheidung(BaseModel):
    ja: bool


def _zeige(eintrag: dict, konto: dict) -> dict:
    sicht = {feld: eintrag[feld] for feld in FELDER}
    sicht["von"] = eintrag.get("von_name") if eintrag["bereich"] == "firma" else None
    sicht["aenderbar"] = ablage.darf_aendern(konto, eintrag)
    return sicht


@router.get("")
def uebersicht(konto: dict = Depends(aktuelles_konto)) -> dict:
    eintraege = ablage.liste(konto)
    return {
        "ich": [_zeige(e, konto) for e in eintraege["ich"]],
        "firma": [_zeige(e, konto) for e in eintraege["firma"]],
        "vorschlaege": [_zeige(e, konto) for e in eintraege["vorschlaege"]],
        "frueher": [{**_zeige(e, konto), "aenderbar": False, "abgeloest": e["abgeloest_durch"] is not None} for e in ablage.frueher(konto)],
        "arten": {"ich": ICH, "firma": FIRMA},
        "kennenlernen": kennenlernen.stand(eintraege["ich"]),
        "darf_entscheiden": ablage.ist_leitung(konto),
        "lernt": hintergrund.lernt(konto["id"]),
    }


@router.patch("/{eintrag_id}")
def aendern(eintrag_id: UUID, eingabe: TextEingabe, konto: dict = Depends(aktuelles_konto)) -> dict:
    try:
        geaendert = ablage.aendere(konto, eintrag_id, eingabe.text)
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None
    if not geaendert:
        raise HTTPException(404, "Diesen Eintrag gibt es nicht oder du darfst ihn nicht ändern")
    protokolliere(konto["firma_id"], "gedaechtnis", "geaendert", konto["id"], einzelheiten={"eintrag": str(eintrag_id)})
    return {"status": "geaendert"}


@router.post("/{eintrag_id}/beenden")
def beenden(eintrag_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Gilt nicht mehr (etwa ein abgeschlossenes Vorhaben). Bleibt unter „Früher“ sichtbar."""
    if not ablage.beende(konto, eintrag_id):
        raise HTTPException(404, "Diesen Eintrag gibt es nicht oder du darfst ihn nicht ändern")
    protokolliere(konto["firma_id"], "gedaechtnis", "beendet", konto["id"], einzelheiten={"eintrag": str(eintrag_id)})
    return {"status": "beendet"}


@router.delete("/{eintrag_id}")
def loeschen(eintrag_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    if not ablage.loesche(konto, eintrag_id):
        raise HTTPException(404, "Diesen Eintrag gibt es nicht oder du darfst ihn nicht löschen")
    protokolliere(konto["firma_id"], "gedaechtnis", "geloescht", konto["id"], einzelheiten={"eintrag": str(eintrag_id)})
    return {"status": "geloescht"}


@router.post("/{eintrag_id}/entscheiden")
def entscheiden(eintrag_id: UUID, eingabe: Entscheidung, konto: dict = Depends(aktuelles_konto)) -> dict:
    vorschlag = ablage.entscheide(konto, eintrag_id, eingabe.ja)
    if vorschlag is None:
        raise HTTPException(404, "Diesen Vorschlag gibt es nicht, oder du darfst nicht darüber entscheiden")
    protokolliere(konto["firma_id"], "gedaechtnis", "vorschlag_angenommen" if eingabe.ja else "vorschlag_abgelehnt",
                  konto["id"], einzelheiten={"eintrag": str(eintrag_id), "text": vorschlag["text"]})
    return {"status": "gilt" if eingabe.ja else "verworfen"}


@router.post("/probe")
async def probe_laufen_lassen(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Prüft an Beispielgesprächen, ob das Lernen richtig sortiert. Nur in der Test-Umgebung."""
    if not demo_anmeldung():
        raise HTTPException(403, "Die Probe gibt es nur in der Test-Umgebung")
    return await probe.pruefe_alle()
