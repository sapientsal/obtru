"""Die Adressen der Portale: verbinden, abmelden, fragen, sehen, was herauskam."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, SecretStr

from server.anbindungen import tuer as anbindungen
from server.kern.tuer import aktuelles_konto, grenze_erreicht
from server.portale import ablage, ablauf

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
        erkundet = ablauf.erkundung(konto, portal)
        portale.append({"id": portal.id, "name": portal.name, "beispiel": portal.beispiel, "vorschlag": portal.vorschlag, "erkundung": erkundet,
                        "startseite": ablauf.startseite(konto, portal) if verbindung else "",
                        "seiten": len(ablage.karte(konto, portal.id)) if verbindung else 0,
                        "freigeschaltet": anbindungen.ist_an(konto["firma_id"], portal.adapter), "verbunden": verbindung is not None,
                        **({feld: verbindung[feld] for feld in ("email", "status", "fehler", "verbunden_am", "zuletzt_abgerufen_am")} if verbindung else {})})
    ablage.haenge_ab(konto)
    return {"portale": portale, "anfragen": [{**anfrage, "bild": ablauf.bild(anfrage["id"]) is not None} for anfrage in ablage.anfragen(konto)]}


class Anmeldung(BaseModel):
    adresse: str
    benutzer: str                # E-Mail-Adresse, oder bei art "name_pin" der Name auf der Login-Seite
    passwort: SecretStr          # Passwort oder PIN: wird nur eingetippt, nie gespeichert und nie protokolliert
    art: str = "passwort"


@router.post("/{portal_id}/anmelden", status_code=202)
async def anmelden(portal_id: str, eingabe: Anmeldung, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Startet das Einloggen. Den Stand und die Live-Ansicht gibt es unter /{portal_id}/anmeldung."""
    portal = _portal(portal_id)
    if not anbindungen.ist_an(konto["firma_id"], portal.adapter):
        raise HTTPException(403, f"{portal.name} ist für eure Firma nicht freigeschaltet")
    try:
        ablauf.starte_anmeldung(konto, portal, eingabe.adresse, eingabe.benutzer, eingabe.passwort.get_secret_value(), eingabe.art)
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None
    return {"status": "laeuft"}


def _live(konto: dict, portal_id: str):
    ansicht = ablauf.live(konto, _portal(portal_id))
    if ansicht is None:
        raise HTTPException(404, "Gerade läuft keine Anmeldung")
    return ansicht


@router.get("/{portal_id}/anmeldung")
def anmeldung(portal_id: str, konto: dict = Depends(aktuelles_konto)) -> dict:
    ansicht = _live(konto, portal_id)
    return {"zustand": ansicht.zustand, "meldung": ansicht.meldung, "bild": bool(ansicht.bild)}


@router.get("/{portal_id}/anmeldung/bild")
def anmeldung_bild(portal_id: str, konto: dict = Depends(aktuelles_konto)) -> Response:
    ansicht = _live(konto, portal_id)
    if not ansicht.bild or ansicht.zustand != "braucht_dich":
        raise HTTPException(404, "Gerade gibt es kein Bild")
    return Response(ansicht.bild, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


class Klick(BaseModel):
    x: float
    y: float


@router.post("/{portal_id}/anmeldung/klick")
def anmeldung_klick(portal_id: str, eingabe: Klick, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Die Person hat im Bild getippt. Nur während sie gebraucht wird."""
    ansicht = _live(konto, portal_id)
    if ansicht.zustand != "braucht_dich":
        raise HTTPException(409, "Gerade wirst du nicht gebraucht")
    ansicht.klicke(eingabe.x, eingabe.y)
    return {"status": "geklickt"}


class Eingabe(BaseModel):
    text: SecretStr              # zum Beispiel die PIN: geht nur in den Browser, wird nicht festgehalten


@router.post("/{portal_id}/anmeldung/text")
def anmeldung_text(portal_id: str, eingabe: Eingabe, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Die Person tippt etwas ein. Es landet dort, wo sie zuletzt im Bild getippt hat."""
    ansicht = _live(konto, portal_id)
    if ansicht.zustand != "braucht_dich":
        raise HTTPException(409, "Gerade wirst du nicht gebraucht")
    ansicht.tippe(eingabe.text.get_secret_value())
    return {"status": "getippt"}


@router.post("/{portal_id}/anmeldung/weiter")
def anmeldung_weiter(portal_id: str, konto: dict = Depends(aktuelles_konto)) -> dict:
    ansicht = _live(konto, portal_id)
    if ansicht.zustand != "braucht_dich":
        raise HTTPException(409, "Gerade wirst du nicht gebraucht")
    ansicht.weiter.set()
    return {"status": "weiter"}


@router.delete("/{portal_id}/anmeldung")
def anmeldung_abbrechen(portal_id: str, konto: dict = Depends(aktuelles_konto)) -> dict:
    _live(konto, portal_id).abbruch.set()
    return {"status": "abgebrochen"}


@router.post("/{portal_id}/erkunden", status_code=202)
async def erkunden(portal_id: str, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Das Portal neu kennenlernen, zum Beispiel nach einem großen Umbau."""
    portal = _portal(portal_id)
    if portal not in ablauf.verbunden(konto):
        raise HTTPException(409, f"{portal.name} ist nicht verbunden")
    if grenze_erreicht(konto["firma_id"], "ki_aufrufe"):
        raise HTTPException(402, "Die KI-Aufrufe dieses Monats sind aufgebraucht")
    return {"status": "laeuft" if ablauf.starte_erkunden(konto, portal) else "laeuft_schon"}


class Startseite(BaseModel):
    adresse: str                 # leer: wieder die übliche Startseite


@router.put("/{portal_id}/startseite", status_code=202)
async def startseite(portal_id: str, eingabe: Startseite, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Wo Obtru im Portal anfängt. Danach lernt es das Portal von dort aus neu kennen."""
    portal = _portal(portal_id)
    try:
        ablauf.setze_startseite(konto, portal, eingabe.adresse)
    except LookupError as fehler:
        raise HTTPException(409, str(fehler)) from None
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None
    if grenze_erreicht(konto["firma_id"], "ki_aufrufe"):
        return {"status": "gespeichert"}
    return {"status": "laeuft" if ablauf.starte_erkunden(konto, portal) else "laeuft_schon"}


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
