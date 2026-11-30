"""Die Adressen der Anbindungen: ansehen und schalten."""

from collections.abc import Callable

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, SecretStr

from server.anbieter import tuer as anbieter
from server.anbindungen import ablage, gmail, google_kalender, outlook, verbindung
from server.kern.tuer import aktuelles_konto, protokolliere

router = APIRouter(prefix="/anbindungen")
_bei_trennen: list[Callable[[dict, str], None]] = []


_bei_verbinden: list[Callable[[dict], None]] = []


def bei_verbinden(danach: Callable[[dict], None]) -> None:
    """Andere Module melden hier an, was direkt nach dem Verbinden geschieht (Konto mit id und firma_id)."""
    _bei_verbinden.append(danach)


def bei_trennen(aufraeumen: Callable[[dict, str], None]) -> None:
    """Andere Module melden hier an, was sie löschen, wenn jemand eine Verbindung trennt (Konto, Adapter)."""
    _bei_trennen.append(aufraeumen)


class Schalter(BaseModel):
    an: bool


@router.get("")
def uebersicht(konto: dict = Depends(aktuelles_konto)) -> dict:
    return {"anbindungen": ablage.stand(konto["firma_id"]), "darf_schalten": konto["rolle"] in ablage.LEITUNG,
            "verbindungen": verbindung.stand(konto), "outlook_eingerichtet": outlook.eingerichtet(),
            "google_eingerichtet": google_kalender.eingerichtet()}


@router.post("/outlook/verbinden")
def outlook_verbinden(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Gibt die Adresse bei Microsoft zurück, auf der die Person das Lesen erlaubt."""
    try:
        return {"adresse": outlook.anmelde_adresse(konto)}
    except anbieter.AnbieterFehler as fehler:
        raise HTTPException(409, str(fehler)) from None


@router.get("/outlook/rueckweg")
async def outlook_rueckweg(code: str = "", state: str = "", error: str = "") -> RedirectResponse:
    """Hierhin schickt Microsoft die Person nach der Anmeldung zurück. Danach geht es weiter in die Web-App."""
    ziel = f"{outlook.web_adresse()}/?anbindung=outlook"
    if error or not code:
        return RedirectResponse(f"{ziel}&ergebnis=abgebrochen")
    try:
        konto = await outlook.schliesse_ab(code, state)
    except anbieter.AnbieterFehler:
        return RedirectResponse(f"{ziel}&ergebnis=fehler")
    protokolliere(konto["firma_id"], "anbindungen", "verbunden", konto["id"], einzelheiten={"adapter": outlook.ADAPTER})
    for danach in _bei_verbinden:
        danach(konto)
    return RedirectResponse(f"{ziel}&ergebnis=verbunden")


@router.delete("/outlook")
def outlook_trennen(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Trennt das Postfach. Die Zugangsmarken und alles, was daraus gelesen wurde, werden gelöscht."""
    if not verbindung.trenne(konto, outlook.ADAPTER):
        raise HTTPException(404, "Es ist kein Postfach verbunden")
    for aufraeumen in _bei_trennen:
        aufraeumen(konto, outlook.ADAPTER)
    protokolliere(konto["firma_id"], "anbindungen", "getrennt", konto["id"], einzelheiten={"adapter": outlook.ADAPTER})
    return {"status": "getrennt"}


@router.post("/google_kalender/verbinden")
def google_verbinden(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Gibt die Adresse bei Google zurück, auf der die Person den Zugriff auf ihre Termine erlaubt."""
    try:
        return {"adresse": google_kalender.anmelde_adresse(konto)}
    except anbieter.AnbieterFehler as fehler:
        raise HTTPException(409, str(fehler)) from None


@router.get("/google_kalender/rueckweg")
async def google_rueckweg(code: str = "", state: str = "", error: str = "") -> RedirectResponse:
    """Hierhin schickt Google die Person nach der Anmeldung zurück. Danach geht es weiter in die Web-App."""
    ziel = f"{google_kalender.web_adresse()}/?anbindung=google_kalender"
    if error or not code:
        return RedirectResponse(f"{ziel}&ergebnis=abgebrochen")
    try:
        konto = await google_kalender.schliesse_ab(code, state)
    except anbieter.AnbieterFehler:
        return RedirectResponse(f"{ziel}&ergebnis=fehler")
    protokolliere(konto["firma_id"], "anbindungen", "verbunden", konto["id"], einzelheiten={"adapter": google_kalender.ADAPTER})
    for danach in _bei_verbinden:
        danach(konto)
    return RedirectResponse(f"{ziel}&ergebnis=verbunden")


@router.delete("/google_kalender")
def google_trennen(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Trennt den Google Kalender. Die Zugangsmarken und die gelesenen Termine werden gelöscht."""
    if not verbindung.trenne(konto, google_kalender.ADAPTER):
        raise HTTPException(404, "Es ist kein Google Kalender verbunden")
    for aufraeumen in _bei_trennen:
        aufraeumen(konto, google_kalender.ADAPTER)
    protokolliere(konto["firma_id"], "anbindungen", "getrennt", konto["id"], einzelheiten={"adapter": google_kalender.ADAPTER})
    return {"status": "getrennt"}


class GmailZugang(BaseModel):
    email: str
    passwort: SecretStr          # das App-Passwort: wird verschlüsselt gespeichert, nie protokolliert, nie wieder angezeigt


@router.post("/gmail")
async def gmail_verbinden(eingabe: GmailZugang, konto: dict = Depends(aktuelles_konto)) -> dict:
    if not ablage.ist_an(konto["firma_id"], gmail.ADAPTER):
        raise HTTPException(403, "Gmail ist für eure Firma nicht freigeschaltet")
    try:
        await gmail.verbinde(konto, eingabe.email, eingabe.passwort.get_secret_value())
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None
    except anbieter.AnbieterFehler as fehler:
        raise HTTPException(422, str(fehler)) from None
    protokolliere(konto["firma_id"], "anbindungen", "verbunden", konto["id"], einzelheiten={"adapter": gmail.ADAPTER})
    for danach in _bei_verbinden:
        danach(konto)
    return {"status": "verbunden"}


class Postfach(BaseModel):
    an: bool


@router.put("/gmail/postfach")
def gmail_postfach(eingabe: Postfach, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Die Person schaltet ein oder aus, ob Obtru ihr ganzes Gmail-Postfach liest. Beim Ausschalten verschwindet das Gelesene."""
    if not verbindung.setze_postfach(konto, gmail.ADAPTER, eingabe.an):
        raise HTTPException(404, "Gmail ist nicht verbunden")
    protokolliere(konto["firma_id"], "anbindungen", "gmail_postfach_an" if eingabe.an else "gmail_postfach_aus", konto["id"])
    for danach in (_bei_verbinden if eingabe.an else []):
        danach(konto)
    for aufraeumen in ([] if eingabe.an else _bei_trennen):
        aufraeumen(konto, "gmail_postfach")
    return {"postfach": eingabe.an}


@router.post("/gmail/probe")
async def gmail_probe(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Eine Probe-Mail an die eigene Adresse."""
    try:
        adresse = await gmail.probe_mail(konto)
    except LookupError as fehler:
        raise HTTPException(404, str(fehler)) from None
    except anbieter.AnbieterFehler as fehler:
        raise HTTPException(502, str(fehler)) from None
    protokolliere(konto["firma_id"], "anbindungen", "probe_gesendet", konto["id"], einzelheiten={"adapter": gmail.ADAPTER})
    return {"status": "gesendet", "an": adresse}


@router.delete("/gmail")
def gmail_trennen(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Trennt Gmail. Das App-Passwort wird gelöscht. In Google löscht die Person es am besten auch."""
    if not verbindung.trenne(konto, gmail.ADAPTER):
        raise HTTPException(404, "Gmail ist nicht verbunden")
    for aufraeumen in _bei_trennen:
        aufraeumen(konto, gmail.ADAPTER)
    protokolliere(konto["firma_id"], "anbindungen", "getrennt", konto["id"], einzelheiten={"adapter": gmail.ADAPTER})
    return {"status": "getrennt"}


@router.put("/{adapter}")
def schalten(adapter: str, eingabe: Schalter, konto: dict = Depends(aktuelles_konto)) -> dict:
    try:
        if not ablage.schalte(konto, adapter, eingabe.an):
            raise HTTPException(403, "Anbindungen schaltet nur die Leitung")
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None
    protokolliere(konto["firma_id"], "anbindungen", "eingeschaltet" if eingabe.an else "ausgeschaltet", konto["id"],
                  einzelheiten={"adapter": adapter})
    return {"eingeschaltet": eingabe.an}
