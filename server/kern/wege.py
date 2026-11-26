"""Die Adressen des Kerns: anmelden, abmelden, wer bin ich, Kollegen."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from server.kern import demo, konten, sitzungen, verbrauch
from server.kern.einstellungen import demo_anmeldung
from server.kern.passwort import hash_passwort, pruefe_passwort
from server.kern.zugang import aktuelles_konto, pruefe_firma, schluessel_aus_kopf

router = APIRouter()
_LEERLAUF = hash_passwort("nur-damit-die-pruefung-gleich-lang-dauert")


class Anmeldung(BaseModel):
    email: str
    passwort: str


class DemoAnmeldung(BaseModel):
    email: str


def _oeffentlich(konto: dict) -> dict:
    return {feld: konto[feld] for feld in ("id", "email", "name", "rolle")}


def _melde_an(konto: dict) -> dict:
    pruefe_firma(konto["firma_id"])
    return {"schluessel": sitzungen.eroeffne(konto), "konto": _oeffentlich(konto)}


@router.post("/anmelden")
def anmelden(eingabe: Anmeldung) -> dict:
    konto = konten.finde_fuer_anmeldung(eingabe.email)
    stimmt = pruefe_passwort(konto["passwort_hash"] if konto else _LEERLAUF, eingabe.passwort)
    if konto is None or not stimmt or not konto["aktiv"]:
        raise HTTPException(401, "E-Mail oder Passwort stimmt nicht")
    return _melde_an(konto)


@router.post("/abmelden")
def abmelden(konto: dict = Depends(aktuelles_konto), schluessel: str = Depends(schluessel_aus_kopf)) -> dict:
    sitzungen.beende(konto, schluessel)
    return {"status": "abgemeldet"}


@router.get("/ich")
def ich(konto: dict = Depends(aktuelles_konto)) -> dict:
    firma = pruefe_firma(konto["firma_id"])
    return {
        "konto": _oeffentlich(konto),
        "firma": {feld: firma[feld] for feld in ("id", "name", "status", "laeuft_ab_am")},
        "verbrauch": verbrauch.stand(konto["firma_id"]),
    }


@router.get("/kollegen")
def kollegen(konto: dict = Depends(aktuelles_konto)) -> list[dict]:
    return [_oeffentlich(zeile) for zeile in konten.sichtbare_konten(konto)]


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
    return _melde_an(konto)
