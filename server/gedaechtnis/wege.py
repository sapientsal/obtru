"""Die Adressen des Gedächtnisses: lesen, ändern, löschen, Vorschläge entscheiden, aufräumen."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from server.gedaechtnis import ablage, aufraeumen, chronik, hintergrund, kennenlernen, probe, pruefsatz
from server.gedaechtnis.arten import FIRMA, ICH
from server.kern.tuer import aktuelles_konto, demo_anmeldung, grenze_erreicht, protokolliere

router = APIRouter(prefix="/gedaechtnis")
FELDER = ("id", "art", "text", "begruendung", "herkunft", "status", "erstellt_am", "geaendert_am", "gilt_seit", "galt_bis",
          "bestaetigt_am", "quelle")


class TextEingabe(BaseModel):
    text: str


class Entscheidung(BaseModel):
    ja: bool


class Aufraeumantwort(BaseModel):
    antwort: str


def _zeige_vorschlag(vorschlag: dict) -> dict:
    """Ein Vorschlag zum Aufräumen, wie die App ihn zeigt: die Frage, die Einträge und welche Antworten es gibt."""
    return {"id": vorschlag["id"], "bereich": vorschlag["bereich"], "art": vorschlag["art"], "frage": aufraeumen.frage(vorschlag),
            "vorschlag": vorschlag["vorschlag"], "grund": vorschlag["grund"], "antworten": aufraeumen.ANTWORTEN[vorschlag["art"]],
            "eintraege": [{"id": e["id"], "text": e["text"], "gilt_seit": e["gilt_seit"], "bestaetigt_am": e["bestaetigt_am"]} for e in vorschlag["eintraege"]]}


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
        "frueher": [{**_zeige(e, konto), "aenderbar": False, "abgeloest": e["abgeloest_durch"] is not None,
                     "wiederherstellbar": ablage.darf_aendern(konto, e)} for e in ablage.frueher(konto)],
        "aufraeumen": [_zeige_vorschlag(v) for v in aufraeumen.offene(konto)],
        "chronik": chronik.liste(konto),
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


@router.post("/{eintrag_id}/wiederherstellen")
def wiederherstellen(eintrag_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Macht einen früheren Eintrag wieder gültig, etwa wenn ein Aufräumen nicht passte."""
    if not ablage.stelle_wieder_her(konto, eintrag_id):
        raise HTTPException(404, "Diesen früheren Eintrag gibt es nicht oder du darfst ihn nicht zurückholen")
    protokolliere(konto["firma_id"], "gedaechtnis", "wiederhergestellt", konto["id"], einzelheiten={"eintrag": str(eintrag_id)})
    return {"status": "gilt"}


@router.delete("/chronik/{chronik_id}")
def chronik_loeschen(chronik_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    if not chronik.loesche(konto, chronik_id):
        raise HTTPException(404, "Diesen Monat gibt es in deiner Chronik nicht")
    protokolliere(konto["firma_id"], "gedaechtnis", "chronik_geloescht", konto["id"])
    return {"status": "geloescht"}


@router.post("/aufraeumen/{vorschlag_id}")
def aufraeumen_entscheiden(vorschlag_id: UUID, eingabe: Aufraeumantwort, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Die Person entscheidet über einen Vorschlag zum Aufräumen. Erst jetzt ändert sich etwas im Gedächtnis."""
    geschehen = aufraeumen.entscheide(konto, vorschlag_id, eingabe.antwort)
    if geschehen is None:
        raise HTTPException(404, "Diesen Vorschlag gibt es nicht (mehr), oder die Antwort passt nicht dazu")
    protokolliere(konto["firma_id"], "gedaechtnis", "aufraeumen_entschieden", konto["id"],
                  einzelheiten={"vorschlag": str(vorschlag_id), "antwort": eingabe.antwort, "geschehen": geschehen})
    return {"status": geschehen}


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


@router.get("/pruefsatz/stand")
def pruefsatz_stand(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Ob der Prüfsatz gerade läuft, und das letzte Ergebnis. Nur für die Leitung."""
    if not ablage.ist_leitung(konto):
        raise HTTPException(403, "Den Prüfsatz sieht nur die Leitung")
    return {**pruefsatz.stand(), "faelle": len(pruefsatz.faelle()), "kategorien": pruefsatz.KATEGORIEN}


@router.post("/pruefsatz")
async def pruefsatz_starten(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Misst an festen Fällen, wie gut sich Obtru erinnert. Läuft gegen die echten Modelle und zählt auf das Kontingent der Firma."""
    if not ablage.ist_leitung(konto):
        raise HTTPException(403, "Den Prüfsatz startet nur die Leitung")
    if grenze_erreicht(konto["firma_id"], "ki_aufrufe"):
        raise HTTPException(429, "Die KI-Aufrufe dieses Monats sind aufgebraucht")
    if not pruefsatz.starte(konto):
        raise HTTPException(409, "Der Prüfsatz läuft gerade schon")
    return pruefsatz.stand()
