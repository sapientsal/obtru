"""Die Adressen der Admin-Seite.

Hinein kommt man mit dem Admin-Passwort aus der Umgebung des Servers (OBTRU_ADMIN_PASSWORT). Nur solange keins
gesetzt ist und DEMO_ANMELDUNG läuft, gibt es noch den Knopf bei den Testkonten. Fehlversuche werden je Herkunft
gebremst (Entscheidung 005).
"""

import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from server.kern import admin, einladungen, kostenbericht, protokoll
from server.kern.bremse import Bremse
from server.kern.einstellungen import demo_anmeldung
from server.kern.zugang import schluessel_aus_kopf

router = APIRouter()
admin_bremse = Bremse()            # eigene Bremse: Fehlversuche am Admin-Passwort sperren keine Firmenkonten
log = logging.getLogger(__name__)


class StatusEingabe(BaseModel):
    status: str


def admin_zugang(schluessel: str = Depends(schluessel_aus_kopf)) -> str:
    if not admin.ist_admin(schluessel):
        raise HTTPException(401, "Nicht als Admin angemeldet")
    return schluessel


def herkunft(anfrage: Request) -> str:
    """Von wo eine Anfrage kommt, für die Bremse. Hinter dem Vorschalt-Server steht die echte Adresse als letzter Eintrag in
    X-Forwarded-For; frühere Einträge kann der Absender selbst erfinden."""
    weitergereicht = [teil.strip() for teil in anfrage.headers.get("x-forwarded-for", "").split(",") if teil.strip()]
    return weitergereicht[-1] if weitergereicht else (anfrage.client.host if anfrage.client else "unbekannt")


@router.get("/admin/zugang")
def zugang() -> dict:
    """Für die Anmeldeseite: auf welchem Weg man zur Admin-Seite kommt."""
    mit = admin.passwort_verlangt()
    return {"mit_passwort": mit, "ohne_passwort": demo_anmeldung() and not mit}


class AdminAnmeldung(BaseModel):
    passwort: str = Field(min_length=1, max_length=200)


@router.post("/admin/anmelden")
def admin_anmelden(eingabe: AdminAnmeldung, anfrage: Request) -> dict:
    if not admin.passwort_verlangt():
        raise HTTPException(404, "Nicht gefunden")
    if not admin.passwort_tauglich():
        raise HTTPException(503, f"Das Admin-Passwort auf dem Server ist zu kurz. Es braucht mindestens {admin.PASSWORT_MINDESTENS} Zeichen.")
    wer = herkunft(anfrage)
    if admin_bremse.gesperrt(wer):
        raise HTTPException(429, "Zu viele Fehlversuche. Bitte in 15 Minuten noch einmal versuchen.")
    if not admin.pruefe_admin_passwort(eingabe.passwort):
        admin_bremse.fehlversuch(wer)
        log.warning("Fehlversuch an der Admin-Anmeldung von %s", wer)
        raise HTTPException(401, "Das Passwort stimmt nicht")
    admin_bremse.erfolg(wer)
    return {"schluessel": admin.eroeffne_sitzung()}


@router.post("/demo/admin-anmelden")
def demo_admin_anmelden() -> dict:
    """Der Knopf bei den Testkonten. Es gibt ihn nur in der Test-Umgebung und nur, solange kein Admin-Passwort gesetzt ist."""
    if not demo_anmeldung() or admin.passwort_verlangt():
        raise HTTPException(404, "Nicht gefunden")
    return {"schluessel": admin.eroeffne_sitzung()}


@router.post("/admin/abmelden")
def abmelden(schluessel: str = Depends(admin_zugang)) -> dict:
    admin.beende_sitzung(schluessel)
    return {"status": "abgemeldet"}


@router.get("/admin/firmen")
def firmen(_: str = Depends(admin_zugang)) -> list[dict]:
    return admin.firmen_uebersicht()


@router.get("/admin/kosten")
def kosten(_: str = Depends(admin_zugang)) -> dict:
    """Kostenrechnung pro Nutzer für den laufenden Monat."""
    return kostenbericht.bericht()


@router.get("/admin/anbieter")
async def anbieter_stand(frisch: bool = False, _: str = Depends(admin_zugang)) -> list[dict]:
    """Wie es um KI-Modell, Stimme und Zuhören steht: arbeitet, Guthaben knapp oder leer, Schlüssel fehlt. Ohne Schlüssel."""
    from server.anbieter import tuer as anbieter          # erst hier, damit der Kern die Anbieter nicht beim Start braucht
    return await anbieter.guthaben_stand(frisch)


@router.post("/admin/firmen/{firma_id}/status")
def status_setzen(firma_id: UUID, eingabe: StatusEingabe, _: str = Depends(admin_zugang)) -> dict:
    try:
        gefunden = admin.setze_status(firma_id, eingabe.status)
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None
    if not gefunden:
        raise HTTPException(404, "Diese Firma gibt es nicht")
    return {"status": eingabe.status}


class Grenzen(BaseModel):
    sprachminuten: int | None = None       # leer: keine Grenze
    ki_aufrufe: int | None = None
    kosten_cent: int | None = None


@router.post("/admin/firmen/{firma_id}/grenzen")
def grenzen_setzen(firma_id: UUID, eingabe: Grenzen, _: str = Depends(admin_zugang)) -> dict:
    """Wie viel eine Firma im Monat verbrauchen darf. Gilt sofort; der Verbrauch des laufenden Monats bleibt stehen."""
    try:
        gefunden = admin.setze_grenzen(firma_id, eingabe.model_dump())
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None
    if not gefunden:
        raise HTTPException(404, "Diese Firma gibt es nicht")
    protokoll.protokolliere(firma_id, "kern", "grenzen_geaendert", None, einzelheiten=eingabe.model_dump())
    return eingabe.model_dump()


class Einladung(BaseModel):
    firma: str
    name: str
    email: str


@router.post("/admin/einladungen", status_code=201)
def einladen(eingabe: Einladung, _: str = Depends(admin_zugang)) -> dict:
    """Legt eine Testfirma mit echtem Konto an. Den Link schickt der Admin der Person; sie legt damit ihr Passwort fest."""
    try:
        ergebnis = einladungen.lade_ein(eingabe.firma, eingabe.name, eingabe.email)
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None
    return {"schluessel": ergebnis["schluessel"], "gueltig_tage": einladungen.GUELTIG_TAGE}


@router.post("/admin/firmen/{firma_id}/uebergeben", status_code=201)
def uebergeben(firma_id: UUID, eingabe: Einladung, _: str = Depends(admin_zugang)) -> dict:
    """Aus einer Testfirma wird eine echte: Das Inhaber-Konto mit allen Daten geht an die Person, sie legt ihr Passwort selbst fest."""
    try:
        ergebnis = einladungen.uebergib(firma_id, eingabe.name, eingabe.email, eingabe.firma)
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None
    except LookupError as fehler:
        raise HTTPException(404, str(fehler)) from None
    protokoll.protokolliere(firma_id, "kern", "testfirma_uebergeben", ergebnis["konto_id"])
    return {"schluessel": ergebnis["schluessel"], "gueltig_tage": einladungen.GUELTIG_TAGE}
