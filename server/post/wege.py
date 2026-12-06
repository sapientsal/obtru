"""Die Adressen für Mails und Termine: Überblick, jetzt abrufen, Probe."""

import asyncio
import time
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from server.anbieter import tuer as anbieter
from server.anbindungen import tuer as anbindungen

from server.kern.tuer import aktuelles_konto, demo_anmeldung, grenze_erreicht, protokolliere
from server.post import abruf, dateien, entwerfen, entwuerfe, faecher, geplant, nachfassen, probe, schreiben, senden, signaturen, ueberblick, vorgaenge, wege_dateien, wege_signatur
from server.post.wege_dateien import zeige_datei

router = APIRouter(prefix="/post")
router.include_router(wege_dateien.router)
router.include_router(wege_signatur.router)
PAUSE_SEKUNDEN = 60
_zuletzt: dict[UUID, float] = {}


def _zeige_fach(fach: dict) -> dict:
    return {"id": fach["id"], "dienst": fach["adapter"], "name": faecher.name(fach), "email": fach["email"], "privat": fach["privat"],
            "haupt": fach["fach"] == "", "status": fach["status"], "fehler": fach["fehler"], "zuletzt_abgerufen_am": fach["zuletzt_abgerufen_am"]}


@router.get("")
def uebersicht(konto: dict = Depends(aktuelles_konto)) -> dict:
    eigene = faecher.alle(konto)
    if not eigene:
        return {"verbunden": False}
    erstes = eigene[0]
    gestoert = next((fach for fach in eigene if fach["status"] == "fehler"), None)
    abgerufen = [fach["zuletzt_abgerufen_am"] for fach in eigene if fach["zuletzt_abgerufen_am"]]
    return {"verbunden": True, "email": erstes["email"], "status": "fehler" if gestoert else "verbunden",
            "fehler": f"{faecher.name(gestoert)}: {gestoert['fehler']}" if gestoert and len(eigene) > 1 else (gestoert or erstes)["fehler"],
            "zuletzt_abgerufen_am": max(abgerufen) if abgerufen else None, "postfaecher": [_zeige_fach(fach) for fach in eigene],
            "heute": ueberblick.heute(), **ueberblick.fuer(konto),
            "entwuerfe": [_zeige(entwurf, konto) for entwurf in entwuerfe.liste(konto)],
            "vorgaenge": [_zeige_vorgang(vorgang) for vorgang in vorgaenge.liste(konto)]}


def _zeige_vorgang(vorgang: dict) -> dict:
    return {**{feld: vorgang[feld] for feld in ("id", "status", "betreff", "an_name", "faellig_am", "versuche", "hoechstens", "verlauf")},
            "entwurf_id": vorgang["entwurf_id"]}


class ImBlick(BaseModel):
    mail_id: UUID
    frist_tage: int = vorgaenge.FRIST_TAGE


@router.post("/vorgaenge", status_code=201)
def im_blick_behalten(eingabe: ImBlick, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Eine eigene gesendete Mail im Blick behalten: Obtru fasst nach, wenn keine Antwort kommt, immer erst nach dem Ja."""
    try:
        nummer = nachfassen.im_blick_aus_mail(konto, eingabe.mail_id, min(max(eingabe.frist_tage, 1), 30))
    except LookupError as fehler:
        raise HTTPException(404, str(fehler)) from None
    if nummer is None:
        raise HTTPException(409, "Diese Mail ist schon im Blick")
    protokolliere(konto["firma_id"], "post", "im_blick", konto["id"], einzelheiten={"vorgang": str(nummer)})
    return {"id": nummer}


@router.post("/vorgaenge/{vorgang_id}/beenden")
def vorgang_beenden(vorgang_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    if not nachfassen.beende(konto, vorgang_id):
        raise HTTPException(404, "Diesen Vorgang gibt es nicht, oder er ist schon abgeschlossen")
    protokolliere(konto["firma_id"], "post", "vorgang_beendet", konto["id"], einzelheiten={"vorgang": str(vorgang_id)})
    return {"status": "beendet"}


def _zeige(entwurf: dict, konto: dict) -> dict:
    angehaengt = dateien.liste(konto, entwurf["id"])
    hindernis = entwuerfe.bereit_zum_senden(entwurf, angehaengt) if entwurf["status"] != "wird_geschrieben" else ""
    return {**{feld: entwurf[feld] for feld in ("id", "status", "anlass", "an", "an_name", "betreff", "text", "offene_punkte", "fehler")},
            "im_blick": entwurf["im_blick"], "senden_am": entwurf["senden_am"], "nachfassen": entwurf["vorgang_id"] is not None,
            "antwort": bool(entwurf["bezug_fremd_id"]), "schritt": schreiben.schritt(entwurf["id"]), "bezug_id": entwurf["bezug_mail_id"],
            "sendebereit": entwurf["status"] in ("offen", "fehler") and not hindernis, "hindernis": hindernis,
            "dateien": [zeige_datei(datei) for datei in angehaengt], "anhaenge_der_mail": _anhaenge_der_mail(konto, entwurf),
            **_aus_postfach(konto, entwurf)}


def _aus_postfach(konto: dict, entwurf: dict) -> dict:
    """Aus welchem Postfach der Entwurf hinausgeht, und ob die Person es noch wählen kann (nur bei einer neuen Mail)."""
    fach = faecher.fuer_entwurf(konto, entwurf)
    return {"postfach_id": fach["id"] if fach else None, "postfach": faecher.name(fach) if fach else "", "postfach_privat": bool(fach and fach["privat"]),
            "postfach_waehlbar": not entwurf["bezug_fremd_id"],
            "mit_signatur": bool(fach) and (signaturen.hole(konto, fach["id"]) or {}).get("status") == "bestaetigt"}


def _anhaenge_der_mail(konto: dict, entwurf: dict) -> list[dict]:
    """Die Anhänge der Mail, auf die geantwortet wird: die kann die Person mitschicken."""
    bezug = entwuerfe.bezugsmail(konto, entwurf["bezug_mail_id"]) if entwurf["bezug_mail_id"] else None
    return [{"id": a["fremd_id"], "name": a["name"], "groesse": a["groesse"]} for a in (bezug or {}).get("anhaenge") or []]


class NeuerEntwurf(BaseModel):
    mail_id: UUID | None = None
    art: str = "antwort"
    anlass: str = ""
    im_blick: bool = False
    an: list[str] = []
    an_name: str = ""
    postfach_id: UUID | None = None       # aus welchem Postfach eine neue Mail gehen soll; eine Antwort geht aus dem der Mail


class Aenderung(BaseModel):
    postfach_id: UUID | None = None
    im_blick: bool | None = None
    an: list[str] | None = None
    betreff: str | None = None
    text: str | None = None


@router.post("/entwuerfe", status_code=201)
async def entwurf_anstossen(eingabe: NeuerEntwurf, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Lässt Obtru eine Antwort, ein Nachfassen oder eine neue Mail entwerfen. Geschrieben wird im Hintergrund."""
    eigene = faecher.alle(konto)
    if not eigene:
        raise HTTPException(409, "Es ist kein Postfach verbunden")
    if eingabe.postfach_id is not None and faecher.nach_id(konto, eingabe.postfach_id, eigene) is None:
        raise HTTPException(404, "Dieses Postfach gibt es nicht")
    if grenze_erreicht(konto["firma_id"], "ki_aufrufe"):
        raise HTTPException(402, "Die KI-Aufrufe dieses Monats sind aufgebraucht")
    try:
        entwurf_id = entwerfen.bereite_vor(konto, eingabe.anlass, eingabe.mail_id, eingabe.an, eingabe.an_name,
                                           "nachfassen" if eingabe.art == "nachfassen" else "antwort", eingabe.im_blick, eingabe.postfach_id)
    except LookupError as fehler:
        raise HTTPException(404, str(fehler)) from None
    entwerfen.starte_schreiben(konto, entwurf_id)
    return {"id": entwurf_id}


def _uebernimm(konto: dict, entwurf_id: UUID, eingabe: Aenderung) -> None:
    gesetzt = {feld: wert for feld, wert in eingabe.model_dump().items() if wert is not None}
    neues_fach = gesetzt.pop("postfach_id", None)
    if neues_fach is not None and (faecher.nach_id(konto, neues_fach) is None or not entwuerfe.setze_postfach(konto, entwurf_id, neues_fach)):
        raise HTTPException(409, "Das Postfach lässt sich bei diesem Entwurf nicht wählen: Eine Antwort geht immer aus dem Postfach der Mail")
    try:
        if gesetzt and not entwuerfe.aendere(konto, entwurf_id, gesetzt):
            raise HTTPException(404, "Diesen Entwurf gibt es nicht mehr, oder er ist schon gesendet")
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None


@router.patch("/entwuerfe/{entwurf_id}")
def entwurf_aendern(entwurf_id: UUID, eingabe: Aenderung, konto: dict = Depends(aktuelles_konto)) -> dict:
    _uebernimm(konto, entwurf_id, eingabe)
    return {"status": "geaendert"}


@router.post("/entwuerfe/{entwurf_id}/senden")
async def entwurf_senden(entwurf_id: UUID, eingabe: Aenderung, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Das Ja: letzte Änderungen übernehmen, freigeben, senden. Wurde der Text geändert, lernt das Gedächtnis den Stil."""
    _uebernimm(konto, entwurf_id, eingabe)
    try:
        ergebnis = await asyncio.to_thread(senden.gib_frei, konto, entwurf_id)
    except LookupError as fehler:
        raise HTTPException(404, str(fehler)) from None
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None
    if ergebnis["status"] == "fehler":
        raise HTTPException(502, f"Senden hat nicht geklappt: {ergebnis['fehler']}")
    if ergebnis["korrigiert"]:
        senden.lerne_aus_korrektur(konto, ergebnis["entwurf_ki"], ergebnis["fassung"], "Mail-Entwurf vor dem Senden geändert")
    protokolliere(konto["firma_id"], "post", "gesendet", konto["id"], einzelheiten={"entwurf": str(entwurf_id), "korrigiert": ergebnis["korrigiert"]})
    return {"status": "gesendet"}


class Planung(Aenderung):
    senden_am: datetime


@router.post("/entwuerfe/{entwurf_id}/planen")
def entwurf_planen(entwurf_id: UUID, eingabe: Planung, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Das Ja mit Zeitpunkt: letzte Änderungen übernehmen, dann geht die Mail zur genannten Zeit von selbst hinaus."""
    _uebernimm(konto, entwurf_id, Aenderung(**eingabe.model_dump(exclude={"senden_am"})))
    try:
        wann = geplant.plane(konto, entwurf_id, eingabe.senden_am)
    except LookupError as fehler:
        raise HTTPException(404, str(fehler)) from None
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None
    return {"status": "geplant", "senden_am": wann}


@router.post("/entwuerfe/{entwurf_id}/planung-aufheben")
def entwurf_planung_aufheben(entwurf_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    if not geplant.hebe_auf(konto, entwurf_id):
        raise HTTPException(404, "Für diesen Entwurf ist kein Zeitpunkt geplant")
    return {"status": "offen"}


@router.post("/entwuerfe/{entwurf_id}/verwerfen")
def entwurf_verwerfen(entwurf_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    if not senden.verwirf_von_hand(konto, entwurf_id):
        raise HTTPException(404, "Diesen Entwurf gibt es nicht mehr, oder er ist schon gesendet")
    protokolliere(konto["firma_id"], "post", "verworfen", konto["id"], einzelheiten={"entwurf": str(entwurf_id)})
    return {"status": "verworfen"}


@router.post("/abrufen")
async def abrufen(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Holt jetzt Neues, statt auf den nächsten Lauf zu warten."""
    jetzt = time.monotonic()
    if jetzt - _zuletzt.get(konto["id"], -PAUSE_SEKUNDEN) < PAUSE_SEKUNDEN:
        raise HTTPException(429, "Ich habe gerade erst abgerufen. Versuch es in einer Minute noch einmal.")
    _zuletzt[konto["id"]] = jetzt
    try:
        ergebnis = await abruf.rufe_ab(konto)
    except anbieter.AnbieterFehler as fehler:
        raise HTTPException(502, str(fehler)) from None
    if ergebnis is None:
        raise HTTPException(409, "Es ist kein Postfach verbunden, oder es wird gerade abgerufen")
    return ergebnis


@router.post("/probe")
async def probe_laufen_lassen(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Prüft an Beispiel-Mails das Einordnen. Nur in der Test-Umgebung."""
    if not demo_anmeldung():
        raise HTTPException(403, "Die Probe gibt es nur in der Test-Umgebung")
    return await probe.pruefe_alle()
