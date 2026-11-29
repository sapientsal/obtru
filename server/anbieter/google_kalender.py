"""Google Kalender: Anmeldung bei Google (OAuth), Termine lesen, anlegen, ändern und absagen.

Das Gmail-App-Passwort reicht für den Kalender nicht; Google erlaubt ihn nur mit dieser Anmeldung.
Obtru bittet nur um das Recht auf Termine (calendar.events), nicht auf Mails oder andere Kalender-Einstellungen.
Eingetragen wird nur nach dem Ja der Person (Werkzeug „termin_eintragen“). Hat ein Termin Teilnehmer,
verschickt Google die Einladung oder Absage (sendUpdates=all).
"""

import os
import time
from datetime import datetime
from urllib.parse import quote, urlencode
from zoneinfo import ZoneInfo

import httpx

from server.anbieter.form import AnbieterFehler

ANMELDUNG = "https://accounts.google.com/o/oauth2/v2/auth"
MARKEN = "https://oauth2.googleapis.com/token"
PROFIL = "https://openidconnect.googleapis.com/v1/userinfo"
KALENDER = "https://www.googleapis.com/calendar/v3/calendars/primary/events"
RECHTE = "openid email https://www.googleapis.com/auth/calendar.events"
ZEITZONE = "Europe/Berlin"
ORT = ZoneInfo(ZEITZONE)


class OhneSchreibrecht(AnbieterFehler):
    """Google erlaubt Obtru das Eintragen nicht (Recht fehlt). Die Person muss den Kalender neu verbinden."""


def eingerichtet() -> bool:
    return bool(os.environ.get("GOOGLE_CLIENT_ID", "").strip() and os.environ.get("GOOGLE_CLIENT_SECRET", "").strip())


def _app() -> dict[str, str]:
    if not eingerichtet():
        raise AnbieterFehler("GOOGLE_CLIENT_ID oder GOOGLE_CLIENT_SECRET fehlt")
    return {"client_id": os.environ["GOOGLE_CLIENT_ID"].strip(), "client_secret": os.environ["GOOGLE_CLIENT_SECRET"].strip()}


def anmelde_adresse(rueckweg: str, zustand: str) -> str:
    """Die Adresse bei Google. access_type=offline und prompt=consent, damit Google eine dauerhafte Erneuerung mitgibt."""
    werte = {"client_id": _app()["client_id"], "redirect_uri": rueckweg, "response_type": "code", "scope": RECHTE,
             "access_type": "offline", "prompt": "consent", "include_granted_scopes": "true", "state": zustand}
    return f"{ANMELDUNG}?{urlencode(werte)}"


def deute_marken(antwort: dict, jetzt: float | None = None) -> dict:
    if "access_token" not in antwort:
        raise AnbieterFehler(f"Google: {antwort.get('error_description') or antwort.get('error') or 'keine Zugangsmarke erhalten'}"[:300])
    return {"zugang": antwort["access_token"], "erneuerung": antwort.get("refresh_token", ""),
            "laeuft_ab": (jetzt or time.time()) + int(antwort.get("expires_in", 3600))}


async def _marken(werte: dict) -> dict:
    try:
        async with httpx.AsyncClient(timeout=20) as kunde:
            antwort = await kunde.post(MARKEN, data={**_app(), **werte})
    except httpx.HTTPError as fehler:
        raise AnbieterFehler(f"Google nicht erreichbar: {fehler}") from fehler
    try:
        return deute_marken(antwort.json())
    except ValueError as fehler:
        raise AnbieterFehler(f"Google {antwort.status_code}: unlesbare Antwort") from fehler


async def tausche_code(code: str, rueckweg: str) -> dict:
    return await _marken({"grant_type": "authorization_code", "code": code, "redirect_uri": rueckweg})


async def erneuere(erneuerung: str) -> dict:
    marken = await _marken({"grant_type": "refresh_token", "refresh_token": erneuerung})
    marken["erneuerung"] = marken["erneuerung"] or erneuerung          # Google gibt meist keine neue mit
    return marken


async def _rufe(methode: str, zugang: str, adresse: str, werte: dict | None = None, daten: dict | None = None) -> dict:
    try:
        async with httpx.AsyncClient(timeout=30) as kunde:
            antwort = await kunde.request(methode, adresse, params=werte, json=daten, headers={"Authorization": f"Bearer {zugang}"})
    except httpx.HTTPError as fehler:
        raise AnbieterFehler(f"Google nicht erreichbar: {fehler}") from fehler
    if antwort.status_code == 403:
        raise OhneSchreibrecht("Google erlaubt Obtru das Eintragen nicht. Bitte den Google Kalender unter Anbindungen neu verbinden.")
    if antwort.status_code in (404, 410):
        raise AnbieterFehler("Diesen Termin gibt es im Google Kalender nicht mehr")
    if antwort.status_code >= 400:
        raise AnbieterFehler(f"Google {antwort.status_code}: {antwort.text[:200]}")
    return antwort.json() if antwort.content else {}


async def profil(zugang: str) -> dict:
    daten = await _rufe("GET", zugang, PROFIL)
    return {"name": daten.get("name") or daten.get("email", ""), "email": daten.get("email", "")}


def _zeit(teil: dict) -> tuple[str, bool]:
    if teil.get("date"):
        return f"{teil['date']}T00:00:00", True
    return (teil.get("dateTime") or "")[:19], False


def deute_termin(roh: dict) -> dict:
    """Ein Termin von Google in unserer Form (deutsche Zeit, ohne Zeitzone), wie bei Outlook."""
    beginn, ganztag = _zeit(roh.get("start") or {})
    ende, _ = _zeit(roh.get("end") or {})
    teilnehmer = [a.get("displayName") or a.get("email", "") for a in roh.get("attendees") or [] if not a.get("self")]
    return {"fremd_id": roh["id"], "titel": (roh.get("summary") or "").strip() or "Ohne Titel", "beginn": beginn, "ende": ende,
            "ganztag": ganztag, "ort": (roh.get("location") or "").strip(), "online": bool(roh.get("hangoutLink") or roh.get("conferenceData")),
            "teilnehmer": [t for t in teilnehmer if t][:30], "abgesagt": roh.get("status") == "cancelled"}


async def termine(zugang: str, von: datetime, bis: datetime) -> list[dict]:
    """Termine zwischen zwei Zeitpunkten (deutsche Zeit), der Reihe nach. Abgesagte fallen weg."""
    werte = {"timeMin": von.replace(tzinfo=ORT).isoformat(), "timeMax": bis.replace(tzinfo=ORT).isoformat(), "singleEvents": "true",
             "orderBy": "startTime", "timeZone": ZEITZONE, "maxResults": 250}
    gefunden: list[dict] = []
    while len(gefunden) < 300:
        daten = await _rufe("GET", zugang, KALENDER, werte)
        gefunden += [deute_termin(roh) for roh in daten.get("items", [])]
        if not daten.get("nextPageToken"):
            break
        werte = {**werte, "pageToken": daten["nextPageToken"]}
    return [t for t in gefunden if not t["abgesagt"]]


def als_ereignis(termin: dict) -> dict:
    """Unsere Form (titel, beginn, ende als 2026-12-04T10:00:00 deutscher Zeit, ganztag, ort, teilnehmer, notiz) für Google."""
    if termin.get("ganztag"):
        zeiten = {"start": {"date": termin["beginn"][:10]}, "end": {"date": termin["ende"][:10]}}
    else:
        zeiten = {"start": {"dateTime": termin["beginn"][:19], "timeZone": ZEITZONE}, "end": {"dateTime": termin["ende"][:19], "timeZone": ZEITZONE}}
    return {"summary": termin["titel"], "location": termin.get("ort") or "", "description": termin.get("notiz") or "", **zeiten,
            "attendees": [{"email": a} for a in termin.get("teilnehmer") or []]}


async def lege_an(zugang: str, termin: dict) -> str:
    return (await _rufe("POST", zugang, KALENDER, {"sendUpdates": "all"}, als_ereignis(termin)))["id"]


async def aendere(zugang: str, fremd_id: str, termin: dict) -> None:
    await _rufe("PATCH", zugang, f"{KALENDER}/{quote(fremd_id, safe='')}", {"sendUpdates": "all"}, als_ereignis(termin))


async def sage_ab(zugang: str, fremd_id: str) -> None:
    await _rufe("DELETE", zugang, f"{KALENDER}/{quote(fremd_id, safe='')}", {"sendUpdates": "all"})
