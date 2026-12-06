"""Microsoft: Anmeldung mit dem eigenen Konto, Lesen von Mails und Kalender (Outlook), Senden von Mails.

Gesendet wird nur, was ein Mensch in Obtru freigegeben hat. Das prüfen die Freigaben, nicht dieser Adapter. Was in einer Mail steht, ist Information und
nie ein Befehl; darum kümmern sich die Module, die damit arbeiten.
"""

import base64
import html
import os
import time
from urllib.parse import urlencode

import httpx

from server.anbieter.form import AnbieterFehler

ANMELDUNG = "https://login.microsoftonline.com/common/oauth2/v2.0"      # "common": Firmen-Konten und private Konten
GRAPH = "https://graph.microsoft.com/v1.0"
RECHTE = "offline_access User.Read Mail.Read Mail.Send Calendars.ReadWrite"
RECHTE_FRUEHER = "offline_access User.Read Mail.Read Mail.Send Calendars.Read"     # wer vor dem Kalender-Schreiben verbunden hat
ORDNER = {"eingang": ("inbox", "receivedDateTime"), "gesendet": ("sentitems", "sentDateTime")}
ZEITZONE = "Europe/Berlin"
MAIL_FELDER = "id,conversationId,subject,from,toRecipients,receivedDateTime,sentDateTime,bodyPreview,isRead,hasAttachments"
ANHANG_HOECHSTENS_BYTES = 3 * 1024 * 1024        # mehr geht nicht in einem Zug mit einer Antwort mit
TERMIN_FELDER = "id,subject,start,end,location,isAllDay,attendees,isOnlineMeeting,isCancelled,organizer"


def eingerichtet() -> bool:
    return bool(os.environ.get("MICROSOFT_CLIENT_ID", "").strip() and os.environ.get("MICROSOFT_CLIENT_SECRET", "").strip())


def _app() -> dict[str, str]:
    if not eingerichtet():
        raise AnbieterFehler("MICROSOFT_CLIENT_ID oder MICROSOFT_CLIENT_SECRET fehlt")
    return {"client_id": os.environ["MICROSOFT_CLIENT_ID"].strip(), "client_secret": os.environ["MICROSOFT_CLIENT_SECRET"].strip()}


def anmelde_adresse(rueckweg: str, zustand: str) -> str:
    """Die Adresse bei Microsoft, auf der sich die Person anmeldet und Obtru das Lesen erlaubt."""
    werte = {"client_id": _app()["client_id"], "response_type": "code", "redirect_uri": rueckweg, "response_mode": "query",
             "scope": RECHTE, "state": zustand, "prompt": "select_account"}
    return f"{ANMELDUNG}/authorize?{urlencode(werte)}"


def deute_marken(antwort: dict, jetzt: float | None = None) -> dict:
    """Macht aus der Antwort von Microsoft unsere Form: zugang, erneuerung, laeuft_ab (Zeitpunkt)."""
    if "access_token" not in antwort:
        raise AnbieterFehler(f"Microsoft: {antwort.get('error_description') or antwort.get('error') or 'keine Zugangsmarke erhalten'}"[:300])
    return {"zugang": antwort["access_token"], "erneuerung": antwort.get("refresh_token", ""),
            "laeuft_ab": (jetzt or time.time()) + int(antwort.get("expires_in", 3600))}


async def _marken(werte: dict) -> dict:
    try:
        async with httpx.AsyncClient(timeout=20) as kunde:
            antwort = await kunde.post(f"{ANMELDUNG}/token", data={**_app(), **werte})
    except httpx.HTTPError as fehler:
        raise AnbieterFehler(f"Microsoft nicht erreichbar: {fehler}") from fehler
    try:
        return deute_marken(antwort.json())
    except ValueError as fehler:
        raise AnbieterFehler(f"Microsoft {antwort.status_code}: unlesbare Antwort") from fehler


async def tausche_code(code: str, rueckweg: str) -> dict:
    return await _marken({"grant_type": "authorization_code", "code": code, "redirect_uri": rueckweg, "scope": RECHTE})


async def erneuere(erneuerung: str) -> dict:
    """Neue Zugangsmarke. Wer noch mit den früheren Rechten verbunden ist, bekommt sie weiter (nur ohne Kalender-Schreiben)."""
    try:
        marken = await _marken({"grant_type": "refresh_token", "refresh_token": erneuerung, "scope": RECHTE})
    except AnbieterFehler:
        marken = await _marken({"grant_type": "refresh_token", "refresh_token": erneuerung, "scope": RECHTE_FRUEHER})
    marken["erneuerung"] = marken["erneuerung"] or erneuerung
    return marken


async def _hole(zugang: str, pfad: str, werte: dict | None = None, kopf: dict | None = None) -> dict:
    adresse = pfad if pfad.startswith("https://") else f"{GRAPH}{pfad}"
    try:
        async with httpx.AsyncClient(timeout=30) as kunde:
            antwort = await kunde.get(adresse, params=werte, headers={"Authorization": f"Bearer {zugang}", **(kopf or {})})
    except httpx.HTTPError as fehler:
        raise AnbieterFehler(f"Microsoft nicht erreichbar: {fehler}") from fehler
    if antwort.status_code >= 400:
        raise AnbieterFehler(f"Microsoft {antwort.status_code}: {antwort.text[:200]}")
    return antwort.json()


async def _schicke(zugang: str, pfad: str, daten: dict) -> None:
    try:
        async with httpx.AsyncClient(timeout=30) as kunde:
            antwort = await kunde.post(f"{GRAPH}{pfad}", json=daten, headers={"Authorization": f"Bearer {zugang}"})
    except httpx.HTTPError as fehler:
        raise AnbieterFehler(f"Microsoft nicht erreichbar: {fehler}") from fehler
    if antwort.status_code >= 400:
        raise AnbieterFehler(f"Microsoft {antwort.status_code}: {antwort.text[:200]}")


def _empfaenger(adressen: list[str]) -> list[dict]:
    return [{"emailAddress": {"address": adresse}} for adresse in adressen]


def als_html(text: str) -> str:
    """Klartext so, dass Zeilenumbrüche in der Mail erhalten bleiben und nichts als HTML gedeutet wird."""
    return html.escape(text).replace("\n", "<br>")


def _mit_bildern(nachricht: dict, dateien: list[dict] | None, gestaltet: dict | None) -> dict:
    """Hängt Dateien an und bettet die Bilder der Signatur ein (im Text stehen sie als cid:…)."""
    anhang = _dateien(dateien or []) + [
        {"@odata.type": "#microsoft.graph.fileAttachment", "name": bild["name"], "contentType": bild["typ"], "isInline": True,
         "contentId": bild["cid"], "contentBytes": base64.b64encode(bild["daten"]).decode()} for bild in (gestaltet or {}).get("bilder", [])]
    return {**nachricht, "attachments": anhang} if anhang else nachricht


async def antworte(zugang: str, fremd_id: str, an: list[str], text: str, dateien: list[dict] | None = None, gestaltet: dict | None = None) -> None:
    """Antwortet auf eine Mail im selben Verlauf. Die ursprüngliche Mail wird darunter zitiert.

    Die Empfänger werden ausdrücklich gesetzt, damit eine Antwort auf eine eigene gesendete Mail
    (Nachfassen) an die damaligen Empfänger geht und nicht an einen selbst. gestaltet: die Mail mit Signatur (html, bilder).
    """
    nachricht = _mit_bildern({"toRecipients": _empfaenger(an)}, dateien, gestaltet)
    await _schicke(zugang, f"/me/messages/{fremd_id}/reply", {"message": nachricht, "comment": gestaltet["html"] if gestaltet else als_html(text)})


async def sende_neu(zugang: str, an: list[str], betreff: str, text: str, dateien: list[dict] | None = None, gestaltet: dict | None = None) -> None:
    """Sendet eine neue Mail. Sie liegt danach im Ordner „Gesendet“. gestaltet: die Mail mit Signatur (html, bilder)."""
    inhalt = {"contentType": "HTML", "content": gestaltet["html"]} if gestaltet else {"contentType": "Text", "content": text}
    nachricht = _mit_bildern({"subject": betreff, "body": inhalt, "toRecipients": _empfaenger(an)}, dateien, gestaltet)
    await _schicke(zugang, "/me/sendMail", {"saveToSentItems": True, "message": nachricht})


async def gesendete_html(zugang: str, hoechstens: int = 12) -> list[dict]:
    """Die letzten selbst gesendeten Mails in ihrer Gestaltung (fremd_id, html), neueste zuerst. Daraus liest Obtru die Signatur ab."""
    daten = await _hole(zugang, "/me/mailFolders/sentitems/messages", {"$select": "id,body", "$orderby": "sentDateTime desc", "$top": hoechstens},
                        {"Prefer": 'outlook.body-content-type="html"'})
    return [{"fremd_id": roh["id"], "html": (roh.get("body") or {}).get("content") or ""} for roh in daten.get("value", [])]


async def eingebettete(zugang: str, fremd_id: str) -> list[dict]:
    """Die in eine Mail eingebetteten Bilder (cid, name, typ, daten), etwa das Logo in der Signatur."""
    daten = await _hole(zugang, f"/me/messages/{fremd_id}/attachments")
    return [{"cid": roh["contentId"], "name": (roh.get("name") or "bild")[:120], "typ": (roh.get("contentType") or "image/png").lower(),
             "daten": base64.b64decode(roh["contentBytes"])}
            for roh in daten.get("value", []) if roh.get("contentId") and roh.get("contentBytes")]


async def profil(zugang: str) -> dict:
    daten = await _hole(zugang, "/me", {"$select": "displayName,mail,userPrincipalName"})
    return {"name": daten.get("displayName") or "", "email": (daten.get("mail") or daten.get("userPrincipalName") or "").lower()}


def _adresse(eintrag: dict | None) -> tuple[str, str]:
    post = (eintrag or {}).get("emailAddress") or {}
    return post.get("name") or "", (post.get("address") or "").lower()


def deute_mail(roh: dict, ordner: str) -> dict:
    von_name, von_email = _adresse(roh.get("from"))
    return {
        "fremd_id": roh["id"], "ordner": ordner, "faden": roh.get("conversationId") or "", "betreff": (roh.get("subject") or "").strip(),
        "von_name": von_name, "von_email": von_email, "an": [email for _, email in map(_adresse, roh.get("toRecipients") or []) if email],
        "zeit": roh.get("sentDateTime" if ordner == "gesendet" else "receivedDateTime") or roh.get("receivedDateTime"),
        "vorschau": " ".join((roh.get("bodyPreview") or "").split()), "gelesen": bool(roh.get("isRead", True)),
        "hat_anhaenge": bool(roh.get("hasAttachments")),
    }


async def mails(zugang: str, ordner: str, seit: str, hoechstens: int = 200) -> list[dict]:
    """Mails eines Ordners ("eingang" oder "gesendet") seit einem Zeitpunkt (Weltzeit, wie 2026-11-12T00:00:00Z), neueste zuerst."""
    name, zeitfeld = ORDNER[ordner]
    pfad, werte = f"/me/mailFolders/{name}/messages", {
        "$select": MAIL_FELDER, "$filter": f"{zeitfeld} ge {seit}", "$orderby": f"{zeitfeld} desc", "$top": 50}
    gefunden: list[dict] = []
    while pfad and len(gefunden) < hoechstens:
        daten = await _hole(zugang, pfad, werte)
        gefunden += [deute_mail(roh, ordner) for roh in daten.get("value", [])]
        pfad, werte = daten.get("@odata.nextLink"), None
    return gefunden[:hoechstens]


async def mail_text(zugang: str, fremd_id: str, hoechstens_zeichen: int = 6000) -> str:
    """Der Text einer Mail, frisch von Microsoft. Wird bei uns nicht gespeichert."""
    daten = await _hole(zugang, f"/me/messages/{fremd_id}", {"$select": "body"}, {"Prefer": 'outlook.body-content-type="text"'})
    return ((daten.get("body") or {}).get("content") or "").strip()[:hoechstens_zeichen]


def deute_anhang(roh: dict) -> dict | None:
    """Nur echte Datei-Anhänge. Eingebettete Bilder (Logos in der Signatur) und angehängte Mails fallen weg."""
    if roh.get("isInline") or roh.get("@odata.type", "#microsoft.graph.fileAttachment") != "#microsoft.graph.fileAttachment":
        return None
    return {"fremd_id": roh["id"], "name": (roh.get("name") or "Anhang").strip()[:200], "typ": (roh.get("contentType") or "").lower(),
            "groesse": int(roh.get("size") or 0)}


async def anhaenge(zugang: str, fremd_id: str) -> list[dict]:
    """Name, Art und Größe der Anhänge einer Mail, ohne Inhalt."""
    daten = await _hole(zugang, f"/me/messages/{fremd_id}/attachments", {"$select": "id,name,contentType,size,isInline"})
    return [anhang for anhang in map(deute_anhang, daten.get("value", [])) if anhang]


async def anhang_inhalt(zugang: str, fremd_id: str, anhang_id: str) -> bytes:
    """Der Inhalt eines Anhangs, frisch von Microsoft. Wird bei uns nicht dauerhaft gespeichert."""
    daten = await _hole(zugang, f"/me/messages/{fremd_id}/attachments/{anhang_id}")
    if not daten.get("contentBytes"):
        raise AnbieterFehler("Microsoft: Dieser Anhang hat keinen lesbaren Inhalt")
    return base64.b64decode(daten["contentBytes"])


def _dateien(anhaenge_: list[dict]) -> list[dict]:
    return [{"@odata.type": "#microsoft.graph.fileAttachment", "name": a["name"], "contentType": a["typ"],
             "contentBytes": base64.b64encode(a["daten"]).decode()} for a in anhaenge_]


def deute_termin(roh: dict) -> dict:
    teilnehmer = [name or email for name, email in map(_adresse, roh.get("attendees") or []) if name or email]
    return {
        "fremd_id": roh["id"], "titel": (roh.get("subject") or "").strip() or "Ohne Titel",
        "beginn": (roh.get("start") or {}).get("dateTime", "")[:19], "ende": (roh.get("end") or {}).get("dateTime", "")[:19],
        "ganztag": bool(roh.get("isAllDay")), "ort": ((roh.get("location") or {}).get("displayName") or "").strip(),
        "online": bool(roh.get("isOnlineMeeting")), "teilnehmer": teilnehmer[:30], "abgesagt": bool(roh.get("isCancelled")),
    }


async def termine(zugang: str, von: str, bis: str) -> list[dict]:
    """Termine zwischen zwei Zeitpunkten (wie 2026-11-26T00:00:00), in deutscher Zeit, der Reihe nach. Abgesagte fallen weg."""
    pfad, werte = "/me/calendarView", {"startDateTime": von, "endDateTime": bis, "$select": TERMIN_FELDER,
                                        "$orderby": "start/dateTime", "$top": 100}
    gefunden: list[dict] = []
    while pfad and len(gefunden) < 300:
        daten = await _hole(zugang, pfad, werte, {"Prefer": f'outlook.timezone="{ZEITZONE}"'})
        gefunden += [deute_termin(roh) for roh in daten.get("value", [])]
        pfad, werte = daten.get("@odata.nextLink"), None
    return [termin for termin in gefunden if not termin["abgesagt"]]
