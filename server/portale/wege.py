"""Die Adressen der Portale: verbinden, abmelden, fragen, sehen, was herauskam."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, SecretStr

from server.anbindungen import tuer as anbindungen
from server.kern.tuer import aktuelles_konto, grenze_erreicht
from server.portale import ablage, ablauf
from server.portale.browser import PortalFehler

router = APIRouter(prefix="/portale")


def _portal(portal_id: str) -> ablauf.Portal:
    portal = ablauf.PORTALE.get(portal_id)
    if portal is None:
        raise HTTPException(404, "Dieses Portal kennt Obtru nicht")
    return portal


@router.get("")
def uebersicht(konto: dict = Depends(aktuelles_konto)) -> dict:
    stand = anbindungen.verbindungen(konto)
    portale = []
    for portal in ablauf.PORTALE.values():
        verbindung = stand.get(portal.adapter)
        portale.append({"id": portal.id, "name": portal.name, "beispiel": portal.beispiel,
                        "freigeschaltet": anbindungen.ist_an(konto["firma_id"], portal.adapter), "verbunden": verbindung is not None,
                        **({feld: verbindung[feld] for feld in ("email", "status", "fehler", "verbunden_am", "zuletzt_abgerufen_am")} if verbindung else {})})
    ablage.haenge_ab(konto)
    return {"portale": portale, "anfragen": ablage.anfragen(konto)}


class Anmeldung(BaseModel):
    adresse: str
    benutzer: str
    passwort: SecretStr          # wird nur eingetippt, nie gespeichert und nie protokolliert


@router.post("/{portal_id}/anmelden")
async def anmelden(portal_id: str, eingabe: Anmeldung, konto: dict = Depends(aktuelles_konto)) -> dict:
    portal = _portal(portal_id)
    if not anbindungen.ist_an(konto["firma_id"], portal.adapter):
        raise HTTPException(403, f"{portal.name} ist für eure Firma nicht freigeschaltet")
    try:
        await ablauf.verbinde(konto, portal, eingabe.adresse, eingabe.benutzer, eingabe.passwort.get_secret_value())
    except (PortalFehler, ValueError) as fehler:
        raise HTTPException(422, str(fehler)) from None
    return {"status": "verbunden"}


@router.delete("/{portal_id}")
def abmelden(portal_id: str, konto: dict = Depends(aktuelles_konto)) -> dict:
    if not ablauf.melde_ab(konto, _portal(portal_id)):
        raise HTTPException(404, "Hier bist du nicht angemeldet")
    return {"status": "abgemeldet"}


class Frage(BaseModel):
    frage: str


@router.post("/{portal_id}/fragen", status_code=201)
async def fragen(portal_id: str, eingabe: Frage, konto: dict = Depends(aktuelles_konto)) -> dict:
    portal = _portal(portal_id)
    if not eingabe.frage.strip():
        raise HTTPException(422, "Die Frage fehlt")
    if grenze_erreicht(konto["firma_id"], "ki_aufrufe"):
        raise HTTPException(402, "Die KI-Aufrufe dieses Monats sind aufgebraucht")
    try:
        return {"id": ablauf.frage(konto, portal, eingabe.frage)}
    except LookupError as fehler:
        raise HTTPException(409, str(fehler)) from None


@router.get("/anfragen/{anfrage_id}/bild")
def bild(anfrage_id: UUID, konto: dict = Depends(aktuelles_konto)) -> Response:
    """Das Bildschirmfoto der Seite, auf der die Antwort stand. Nur für die Person, die gefragt hat."""
    eigene = {anfrage["id"] for anfrage in ablage.anfragen(konto, 50)}
    daten = ablauf.bild(anfrage_id) if anfrage_id in eigene else None
    if not daten:
        raise HTTPException(404, "Dazu gibt es kein Bild (mehr)")
    return Response(daten, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


@router.get("/{portal_id}/fehlbild")
def fehlbild(portal_id: str, konto: dict = Depends(aktuelles_konto)) -> Response:
    """Wie die Login-Seite nach dem letzten gescheiterten Versuch aussah. Hilft herauszufinden, woran es lag."""
    daten = ablauf.fehlbild(konto, _portal(portal_id))
    if not daten:
        raise HTTPException(404, "Dazu gibt es kein Bild")
    return Response(daten, media_type="image/jpeg", headers={"Cache-Control": "no-store"})
