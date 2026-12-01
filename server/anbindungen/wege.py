"""Die Adressen der Anbindungen: ansehen und schalten."""

from collections.abc import Callable
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, SecretStr

from server.anbieter import tuer as anbieter
from server.anbindungen import ablage, gmail, google_kalender, outlook, verbindung
from server.kern.tuer import aktuelles_konto, protokolliere

router = APIRouter(prefix="/anbindungen")
_bei_trennen: list[Callable[..., None]] = []


_bei_verbinden: list[Callable[[dict], None]] = []


def bei_verbinden(danach: Callable[[dict], None]) -> None:
    """Andere Module melden hier an, was direkt nach dem Verbinden geschieht (Konto mit id und firma_id)."""
    _bei_verbinden.append(danach)


def bei_trennen(aufraeumen: Callable[..., None]) -> None:
    """Andere Module melden hier an, was sie aufräumen, wenn jemand eine Verbindung trennt: (Konto, Adapter, Nummer der
    Verbindung). Sie werden gerufen, bevor die Verbindung gelöscht wird."""
    _bei_trennen.append(aufraeumen)


class Schalter(BaseModel):
    an: bool


@router.get("")
def uebersicht(konto: dict = Depends(aktuelles_konto)) -> dict:
    return {"anbindungen": ablage.stand(konto["firma_id"]), "darf_schalten": konto["rolle"] in ablage.LEITUNG,
            "verbindungen": verbindung.stand(konto), "outlook_eingerichtet": outlook.eingerichtet(),
            "google_eingerichtet": google_kalender.eingerichtet(), "postfaecher": verbindung.postfaecher(konto),
            "hoechstens_postfaecher": verbindung.HOECHSTENS_JE_DIENST}


def _trenne(konto: dict, adapter: str, fach: str = "") -> bool:
    """Trennt eine Verbindung. Vorher räumen die anderen Module auf, was daran hing (Mails, Termine, offene Entwürfe)."""
    eigene = next((v for v in verbindung.postfaecher(konto) if v["adapter"] == adapter and v["fach"] == fach), None)
    nummer = eigene["id"] if eigene else (verbindung.stand(konto).get(adapter) or {}).get("id")
    if nummer is None:
        return False
    for aufraeumen in _bei_trennen:
        aufraeumen(konto, adapter, nummer)
    getrennt = verbindung.trenne(konto, adapter, fach)
    protokolliere(konto["firma_id"], "anbindungen", "getrennt", konto["id"], einzelheiten={"adapter": adapter, "weiteres": bool(fach)})
    return getrennt


class PostfachAngaben(BaseModel):
    bezeichnung: str | None = None
    privat: bool | None = None
    postfach: bool | None = None


@router.patch("/postfaecher/{verbindung_id}")
def postfach_aendern(verbindung_id: UUID, eingabe: PostfachAngaben, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Die Person nennt ein Postfach („Geschäftlich“, „Privat“), kennzeichnet es als privat oder schaltet bei Gmail das Lesen."""
    eigenes = verbindung.postfach(konto, verbindung_id)
    if eigenes is None:
        raise HTTPException(404, "Dieses Postfach gibt es nicht")
    verbindung.benenne(konto, verbindung_id, eingabe.bezeichnung, eingabe.privat)
    if eingabe.postfach is not None and eigenes["adapter"] == gmail.ADAPTER and eingabe.postfach != eigenes["postfach"]:
        _schalte_gmail_lesen(konto, eigenes, eingabe.postfach)
    protokolliere(konto["firma_id"], "anbindungen", "postfach_geaendert", konto["id"],
                  einzelheiten={k: w for k, w in (("privat", eingabe.privat), ("postfach", eingabe.postfach)) if w is not None})
    return {"postfach": verbindung.postfach(konto, verbindung_id)}


@router.delete("/postfaecher/{verbindung_id}")
def postfach_trennen(verbindung_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Trennt eines der Postfächer. Zugang und alles, was daraus gelesen wurde, werden gelöscht."""
    eigenes = verbindung.postfach(konto, verbindung_id)
    if eigenes is None or not _trenne(konto, eigenes["adapter"], eigenes["fach"]):
        raise HTTPException(404, "Dieses Postfach gibt es nicht")
    return {"status": "getrennt"}


def _schalte_gmail_lesen(konto: dict, eigenes: dict, an: bool) -> None:
    """Schaltet ein oder aus, ob Obtru ein Gmail-Postfach liest. Beim Ausschalten verschwindet das Gelesene."""
    verbindung.setze_postfach(konto, gmail.ADAPTER, an, eigenes["fach"])
    protokolliere(konto["firma_id"], "anbindungen", "gmail_postfach_an" if an else "gmail_postfach_aus", konto["id"])
    for danach in (_bei_verbinden if an else []):
        danach(konto)
    for aufraeumen in ([] if an else _bei_trennen):
        aufraeumen(konto, "gmail_postfach", eigenes["id"])


@router.post("/outlook/verbinden")
def outlook_verbinden(weiteres: bool = False, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Gibt die Adresse bei Microsoft zurück, auf der die Person das Lesen erlaubt. weiteres: ein Postfach zusätzlich zum ersten."""
    if weiteres and sum(fach["adapter"] == outlook.ADAPTER for fach in verbindung.postfaecher(konto)) >= verbindung.HOECHSTENS_JE_DIENST:
        raise HTTPException(409, f"Mehr als {verbindung.HOECHSTENS_JE_DIENST} Outlook-Postfächer gehen nicht")
    try:
        return {"adresse": outlook.anmelde_adresse(konto, weiteres)}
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
    except (anbieter.AnbieterFehler, verbindung.ZuViele):
        return RedirectResponse(f"{ziel}&ergebnis=fehler")
    protokolliere(konto["firma_id"], "anbindungen", "verbunden", konto["id"], einzelheiten={"adapter": outlook.ADAPTER})
    for danach in _bei_verbinden:
        danach(konto)
    return RedirectResponse(f"{ziel}&ergebnis=verbunden")


@router.delete("/outlook")
def outlook_trennen(konto: dict = Depends(aktuelles_konto)) -> dict:
    """Trennt das Postfach. Die Zugangsmarken und alles, was daraus gelesen wurde, werden gelöscht."""
    if not _trenne(konto, outlook.ADAPTER):
        raise HTTPException(404, "Es ist kein Postfach verbunden")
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
    if not _trenne(konto, google_kalender.ADAPTER):
        raise HTTPException(404, "Es ist kein Google Kalender verbunden")
    return {"status": "getrennt"}


class GmailZugang(BaseModel):
    email: str
    passwort: SecretStr          # das App-Passwort: wird verschlüsselt gespeichert, nie protokolliert, nie wieder angezeigt
    weiteres: bool = False       # als weiteres Postfach neben dem ersten Gmail
    bezeichnung: str = ""


@router.post("/gmail")
async def gmail_verbinden(eingabe: GmailZugang, konto: dict = Depends(aktuelles_konto)) -> dict:
    if not ablage.ist_an(konto["firma_id"], gmail.ADAPTER):
        raise HTTPException(403, "Gmail ist für eure Firma nicht freigeschaltet")
    try:
        await gmail.verbinde(konto, eingabe.email, eingabe.passwort.get_secret_value(), eingabe.weiteres, eingabe.bezeichnung)
    except verbindung.ZuViele as fehler:
        raise HTTPException(409, str(fehler)) from None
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
    """Die Person schaltet ein oder aus, ob Obtru ihr ganzes Gmail-Postfach liest (das Haupt-Gmail). Beim Ausschalten
    verschwindet das Gelesene."""
    eigenes = next((v for v in verbindung.postfaecher(konto) if v["adapter"] == gmail.ADAPTER and v["fach"] == ""), None)
    if eigenes is None:
        raise HTTPException(404, "Gmail ist nicht verbunden")
    _schalte_gmail_lesen(konto, eigenes, eingabe.an)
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
    if not _trenne(konto, gmail.ADAPTER):
        raise HTTPException(404, "Gmail ist nicht verbunden")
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
