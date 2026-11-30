"""Die Adressen der Lead-Recherche: Profil der Firma, Aufträge mit Suchplan, bestätigen (startet die Suche), Funde."""

import asyncio
from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from server.kern.tuer import aktuelles_konto, braucht_rolle, protokolliere
from server.leads import ablage, anrufe, funde, gespraech, handy, kontakt, lauf, quellen, telefon

router = APIRouter(prefix="/leads")


class Wunsch(BaseModel):
    text: str = Field(min_length=5, max_length=1000)


class Stufe(BaseModel):
    stufe: str = Field(pattern="^(schnell|gruendlich)$")


class Anruf(BaseModel):
    ergebnis: str = Field(pattern="^(" + "|".join(anrufe.ERGEBNISSE) + ")$")
    notiz: str = Field(default="", max_length=1000)
    wiedervorlage: date | None = None


class Telefonanlage(BaseModel):
    schluessel_id: str = Field(min_length=4, max_length=200)
    geheimnis: str = Field(min_length=4, max_length=200)
    agent_id: str = Field(min_length=1, max_length=20)


class Nummer(BaseModel):
    nummer: str = Field(default="", max_length=60)


class AufListe(BaseModel):
    an: bool = True


class Profil(BaseModel):
    angebot: str = Field(default="", max_length=600)
    zielkunden: str = Field(default="", max_length=600)
    gebiet: str = Field(default="", max_length=300)
    ausschluesse: str = Field(default="", max_length=600)


def fuer_app(satz: str) -> str:
    """Die Sätze sind für den Gesprächskopf geschrieben. Für die App fallen die Regieanweisungen weg."""
    return satz.replace(" Sag das kurz.", "").replace("Frag kurz: ", "").strip()


@router.get("")
def uebersicht(konto: dict = Depends(aktuelles_konto)) -> dict:
    return {"auftraege": ablage.liste(konto), "funde": funde.liste(konto), "profil": ablage.profil(konto), "kontakt_kosten": kontakt.KOSTEN_TEXT,
            "anrufliste": anrufe.liste(konto), "ergebnisse": {kurz: name for kurz, (name, _) in anrufe.ERGEBNISSE.items()},
            "gesperrt": anrufe.gesperrte(konto), "telefonanlage": telefon.stand(konto),
            "handynummern": {**handy.stand(), **handy.zahlen(konto)},
            **quellen.uebersicht()}


@router.put("/profil")
def profil_aendern(eingabe: Profil, konto: dict = Depends(braucht_rolle("inhaber", "fuehrungskraft"))) -> dict:
    profil = ablage.setze_profil(konto, eingabe.model_dump())
    protokolliere(konto["firma_id"], "leads", "profil_geaendert", konto["id"])
    return profil


@router.post("/auftraege")
async def neuer_auftrag(eingabe: Wunsch, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Ein Auftrag als Text aus der App. Gibt den Suchplan zurück oder, wenn etwas fehlt, die Rückfrage."""
    gesagt: list[str] = []
    eintrag = await gespraech.plane(konto, [eingabe.text], gesagt.append)
    return {"auftrag": eintrag, "meldung": "" if eintrag else fuer_app(gesagt[-1] if gesagt else "")}


async def _frei(konto: dict) -> None:
    if await asyncio.to_thread(ablage.laeuft, konto):
        raise HTTPException(409, "Es läuft schon eine Recherche. Warte, bis sie fertig ist, oder stoppe sie unter Agenten.")


@router.post("/auftraege/{auftrag_id}/bestaetigen")
async def bestaetigen(auftrag_id: UUID, eingabe: Stufe, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Das Ja zum Suchplan: Die Suche startet im Hintergrund."""
    await _frei(konto)
    eintrag = await asyncio.to_thread(gespraech.bestaetige, konto, auftrag_id, eingabe.stufe)
    if eintrag is None:
        raise HTTPException(404, "Dieser Suchplan wartet nicht (mehr) auf ein Ja")
    lauf.starte(konto, eintrag)
    return {**eintrag, "status": "laeuft"}


@router.post("/auftraege/{auftrag_id}/starten")
async def starten(auftrag_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Noch einmal suchen: für einen bestätigten Auftrag, der gestoppt wurde, scheiterte oder schon fertig ist."""
    await _frei(konto)
    eintrag = await asyncio.to_thread(ablage.hole, konto, auftrag_id)
    if eintrag is None or not eintrag["stufe"] or eintrag["status"] not in ("bestaetigt", "gestoppt", "fehler", "fertig"):
        raise HTTPException(404, "Diesen Auftrag kann ich nicht starten")
    protokolliere(konto["firma_id"], "leads", "recherche_gestartet", konto["id"], einzelheiten={"auftrag": str(auftrag_id), "stufe": eintrag["stufe"]})
    lauf.starte(konto, eintrag)
    return {**eintrag, "status": "laeuft"}


async def _suche_kontakte(konto: dict, gesucht: list[dict]) -> dict:
    await _frei(konto)
    gesucht = [f for f in gesucht if f["art"] == "firma"][:lauf.KONTAKTE_HOECHSTENS]
    if not gesucht:
        raise HTTPException(404, "Hier gibt es keine Firma, für die ich einen Kontakt suchen kann")
    auftraege = {a["id"]: a["auftrag"] for a in await asyncio.to_thread(ablage.liste, konto, 200)}
    lauf.starte_kontakte(konto, gesucht, auftraege)
    return {"status": "laeuft", "firmen": len(gesucht)}


@router.post("/funde/{fund_id}/kontakt")
async def kontakt_suchen(fund_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Sucht für eine Firma, wer zuständig ist. Läuft als Recherche-Agent im Hintergrund."""
    fund = await asyncio.to_thread(funde.hole, konto, fund_id)
    return await _suche_kontakte(konto, [fund] if fund else [])


@router.post("/auftraege/{auftrag_id}/kontakte")
async def kontakte_suchen(auftrag_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Sucht die Kontakte für alle Firmen eines Auftrags, die noch keinen haben (höchstens 15 auf einmal)."""
    alle = await asyncio.to_thread(funde.liste, konto, auftrag_id)
    return await _suche_kontakte(konto, [f for f in alle if f["kontakt_stand"] in ("", "fehler")])


@router.post("/funde/{fund_id}/verwerfen")
def fund_verwerfen(fund_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    if not funde.verwirf(konto, fund_id):
        raise HTTPException(404, "Diesen Fund gibt es nicht (mehr)")
    protokolliere(konto["firma_id"], "leads", "fund_verworfen", konto["id"], einzelheiten={"fund": str(fund_id)})
    return {"status": "verworfen"}


@router.post("/auftraege/{auftrag_id}/verwerfen")
def verwerfen(auftrag_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    if not ablage.verwirf(konto, auftrag_id):
        raise HTTPException(404, "Diesen Suchplan gibt es nicht (mehr)")
    protokolliere(konto["firma_id"], "leads", "suchplan_verworfen", konto["id"], einzelheiten={"auftrag": str(auftrag_id)})
    return {"status": "verworfen"}


@router.post("/funde/{fund_id}/liste")
def auf_liste(fund_id: UUID, eingabe: AufListe, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Nimmt einen Fund auf die Anrufliste oder wieder herunter."""
    try:
        if not anrufe.setze_auf_liste(konto, fund_id, eingabe.an):
            raise HTTPException(404, "Diesen Fund gibt es nicht (mehr)")
    except anrufe.Gesperrt as fehler:
        raise HTTPException(409, f"{fehler}. Dort wollte jemand nicht mehr angerufen werden.") from fehler
    protokolliere(konto["firma_id"], "leads", "auf_anrufliste" if eingabe.an else "von_anrufliste", konto["id"], einzelheiten={"fund": str(fund_id)})
    return {"status": "auf_liste" if eingabe.an else "herunter"}


@router.post("/funde/{fund_id}/anruf")
def anruf_eintragen(fund_id: UUID, eingabe: Anruf, konto: dict = Depends(aktuelles_konto)) -> dict:
    """„Wie lief's?“: hält das Ergebnis eines Anrufs fest und setzt die Wiedervorlage."""
    was = anrufe.halte_fest(konto, fund_id, eingabe.ergebnis, eingabe.notiz, eingabe.wiedervorlage)
    if was is None:
        raise HTTPException(404, "Diesen Fund gibt es nicht (mehr)")
    protokolliere(konto["firma_id"], "leads", "anruf_eingetragen", konto["id"], einzelheiten={"fund": str(fund_id), "ergebnis": eingabe.ergebnis, "weg": "app"})
    return was


@router.delete("/sperren/{sperre_id}")
def entsperren(sperre_id: UUID, konto: dict = Depends(braucht_rolle("inhaber", "fuehrungskraft"))) -> dict:
    """Nimmt eine Firma von der Sperrliste. Nur Inhaber und Führungskräfte, und es steht im Protokoll."""
    if not anrufe.entsperre(konto, sperre_id):
        raise HTTPException(404, "Diesen Eintrag gibt es nicht (mehr)")
    protokolliere(konto["firma_id"], "leads", "sperre_aufgehoben", konto["id"], einzelheiten={"sperre": str(sperre_id)})
    return {"status": "entsperrt"}


@router.put("/telefonanlage")
def telefonanlage_verbinden(eingabe: Telefonanlage, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Verbindet die eigene CloudTalk-Nebenstelle. Die Zugangsdaten liegen danach nur verschlüsselt vor."""
    try:
        return telefon.verbinde(konto, eingabe.schluessel_id, eingabe.geheimnis, eingabe.agent_id)
    except telefon.NichtMoeglich as fehler:
        raise HTTPException(422, str(fehler)) from fehler


@router.delete("/telefonanlage")
def telefonanlage_trennen(konto: dict = Depends(aktuelles_konto)) -> dict:
    if not telefon.trenne(konto):
        raise HTTPException(404, "Es ist keine Telefonanlage verbunden")
    return {"status": "getrennt"}


@router.post("/funde/{fund_id}/anrufen")
async def anrufen(fund_id: UUID, eingabe: Nummer, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Der Tipp der Person: Die Telefonanlage klingelt bei ihr und wählt dann die Nummer."""
    try:
        return await telefon.rufe_an(konto, fund_id, eingabe.nummer)
    except telefon.NichtMoeglich as fehler:
        raise HTTPException(409, str(fehler)) from fehler


@router.post("/kontakte/{kontakt_id}/handynummer")
async def handynummer_anfragen(kontakt_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Der Tipp der Person: beim Datenanbieter die Handynummer einer zuständigen Person nachfragen. Aus, bis es freigeschaltet ist."""
    try:
        await asyncio.to_thread(handy.pruefe, konto, kontakt_id)
        handy.starte(konto, kontakt_id)
    except handy.NichtMoeglich as fehler:
        raise HTTPException(403 if not handy.freigegeben() else 409, str(fehler)) from fehler
    return {"status": "laeuft"}
