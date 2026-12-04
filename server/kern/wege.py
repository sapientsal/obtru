"""Die Adressen des Kerns: anmelden, abmelden, wer bin ich, Kollegen."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from server.kern import admin_wege, demo, einladungen, konten, protokoll, sitzungen, verbrauch
from server.kern.bremse import anmelde_bremse
from server.kern.einstellungen import demo_anmeldung
from server.kern.passwort import hash_passwort, pruefe_passwort
from server.kern.zugang import aktuelles_konto, pruefe_firma, schluessel_aus_kopf

router = APIRouter()
router.include_router(admin_wege.router)
_LEERLAUF = hash_passwort("nur-damit-die-pruefung-gleich-lang-dauert")


class Anmeldung(BaseModel):
    email: str
    passwort: str


class DemoAnmeldung(BaseModel):
    email: str


def _oeffentlich(konto: dict) -> dict:
    return {feld: konto[feld] for feld in ("id", "email", "name", "rolle")}


def _melde_an(konto: dict, weg: str) -> dict:
    pruefe_firma(konto["firma_id"])
    schluessel = sitzungen.eroeffne(konto)
    protokoll.protokolliere(konto["firma_id"], "kern", "anmeldung", konto["id"], einzelheiten={"weg": weg})
    return {"schluessel": schluessel, "konto": _oeffentlich(konto)}


@router.post("/anmelden")
def anmelden(eingabe: Anmeldung) -> dict:
    wer = eingabe.email.strip().lower()
    if anmelde_bremse.gesperrt(wer):
        raise HTTPException(429, "Zu viele Fehlversuche. Bitte in 15 Minuten noch einmal versuchen.")
    konto = konten.finde_fuer_anmeldung(wer)
    stimmt = pruefe_passwort(konto["passwort_hash"] if konto else _LEERLAUF, eingabe.passwort)
    if konto is None or not stimmt or not konto["aktiv"]:
        anmelde_bremse.fehlversuch(wer)
        if konto is not None:
            protokoll.protokolliere(konto["firma_id"], "kern", "anmeldung", konto["id"], ergebnis="abgelehnt")
        raise HTTPException(401, "E-Mail oder Passwort stimmt nicht")
    anmelde_bremse.erfolg(wer)
    return _melde_an(konto, "passwort")


class Einloesen(BaseModel):
    schluessel: str
    passwort: str


@router.post("/einladung")
def einladung_einloesen(eingabe: Einloesen) -> dict:
    """Mit dem Einladungslink das eigene Passwort festlegen. Danach ist man angemeldet."""
    try:
        konto = einladungen.loese_ein(eingabe.schluessel, eingabe.passwort)
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None
    except LookupError as fehler:
        raise HTTPException(410, str(fehler)) from None
    protokoll.protokolliere(konto["firma_id"], "kern", "einladung_eingeloest", konto["id"])
    return _melde_an(konto, "einladung")


@router.post("/abmelden")
def abmelden(konto: dict = Depends(aktuelles_konto), schluessel: str = Depends(schluessel_aus_kopf)) -> dict:
    sitzungen.beende(konto, schluessel)
    protokoll.protokolliere(konto["firma_id"], "kern", "abmeldung", konto["id"])
    return {"status": "abgemeldet"}


@router.get("/ich")
def ich(konto: dict = Depends(aktuelles_konto)) -> dict:
    firma = pruefe_firma(konto["firma_id"])
    return {
        "konto": _oeffentlich(konto),
        "firma": {feld: firma[feld] for feld in ("id", "name", "status", "laeuft_ab_am")},
        "verbrauch": verbrauch.stand(konto["firma_id"]),
        "demo": demo_anmeldung(),
    }


@router.get("/kollegen")
def kollegen(konto: dict = Depends(aktuelles_konto)) -> list[dict]:
    return [_oeffentlich(zeile) for zeile in konten.sichtbare_konten(konto)]


@router.get("/protokoll")
def protokoll_lesen(konto: dict = Depends(aktuelles_konto)) -> list[dict]:
    return protokoll.lies(konto)


@router.get("/demo/konten")
def demo_liste() -> list[dict]:
    """Leer, wenn die Demo-Anmeldung ausgeschaltet ist."""
    return demo.demo_konten() if demo_anmeldung() else []


@router.post("/demo/anmelden")
def demo_anmelden(eingabe: DemoAnmeldung) -> dict:
    if not demo_anmeldung():
        raise HTTPException(404, "Nicht gefunden")
    konto = konten.finde_fuer_anmeldung(eingabe.email)
    if konto is None or not konto["demo_konto"]:
        raise HTTPException(404, "Kein Demo-Konto")
    return _melde_an(konto, "demo")
