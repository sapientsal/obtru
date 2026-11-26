"""Türsteher für jede Anfrage: Wer ist angemeldet, und darf seine Firma rein?"""

from datetime import date

from fastapi import Depends, Header, HTTPException

from server.kern import firmen, sitzungen
from server.kern.firmenstatus import pruefe_zugang


def schluessel_aus_kopf(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Nicht angemeldet")
    return authorization[7:].strip()


def pruefe_firma(firma_id) -> dict:
    """Bricht ab, wenn die Firma gesperrt oder abgelaufen ist."""
    firma = firmen.lies_firma(firma_id)
    if firma is None:
        raise HTTPException(403, "Firma nicht gefunden")
    zugang = pruefe_zugang(firma["status"], firma["laeuft_ab_am"], date.today())
    if not zugang.erlaubt:
        raise HTTPException(403, zugang.grund)
    return firma


def aktuelles_konto(schluessel: str = Depends(schluessel_aus_kopf)) -> dict:
    konto = sitzungen.finde_konto(schluessel)
    if konto is None or not konto["aktiv"]:
        raise HTTPException(401, "Nicht angemeldet")
    pruefe_firma(konto["firma_id"])
    return konto


def konto_aus_schluessel(schluessel: str) -> dict | None:
    """Für Verbindungen ohne Kopfzeile (Sprach-Dienst). None, wenn kein Zugang."""
    try:
        return aktuelles_konto(schluessel)
    except HTTPException:
        return None


def braucht_rolle(*rollen: str):
    """Für Wege, die nur bestimmte Rollen benutzen dürfen."""

    def pruefe(konto: dict = Depends(aktuelles_konto)) -> dict:
        if konto["rolle"] not in rollen:
            raise HTTPException(403, "Dafür reicht deine Rolle nicht aus")
        return konto

    return pruefe
