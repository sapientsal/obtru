"""Gmail als Postfach: neue Mails holen, den Text und Anhänge einer Mail lesen, antworten und neu schreiben (Entscheidung 042).

Verbunden wird Gmail unter Anbindungen mit einem App-Passwort. Gmail-Mails stehen in derselben Tabelle wie Outlook-Mails und
tragen die Kennung „gmail:…“. Gesendet wird wie überall nur nach dem Ja der Person; das prüfen die Freigaben, nicht dieses Modul.
"""

import asyncio
from datetime import UTC, datetime, timedelta

from server.anbieter import tuer as anbieter
from server.anbindungen import tuer as anbindungen
from server.post import ablage

ADAPTER = "gmail"
ERSTER_RUECKBLICK_TAGE = 14
HOECHSTENS = 150


def an(konto: dict) -> bool:
    """Ob Gmail als Postfach dient: verbunden, und die Person hat das Lesen eingeschaltet."""
    return anbindungen.gmail_postfach_zugang(konto) is not None


def ist(fremd_id: str | None) -> bool:
    """Ob eine Mail aus Gmail stammt."""
    return bool(fremd_id) and fremd_id.startswith("gmail:")


def als_mail(roh: dict) -> dict:
    """Aus der Form des Gmail-Adapters wird die Form, in der die Post Mails bewertet und speichert."""
    return {"fremd_id": roh["kennung"], "ordner": roh["ordner"], "faden": roh["faden"][:200], "betreff": roh["betreff"].strip(),
            "von_name": roh["von_name"], "von_email": roh["von_email"], "an": roh["an"], "zeit": roh["zeit"].isoformat(),
            "vorschau": " ".join(roh["text"].split())[:300], "nachricht_id": roh["message_id"].strip()[:400],
            "anhaenge": [{"fremd_id": a["name"], "name": a["name"], "typ": a["typ"], "groesse": a["groesse"]} for a in roh["anhaenge"][:20]]}


async def neue(konto: dict) -> list[dict] | None:
    """Neue Mails aus Eingang und Gesendet. None, wenn Gmail nicht verbunden ist oder die Person das Lesen des Postfachs nicht
    eingeschaltet hat. Fehler stehen danach an der Verbindung."""
    zugang = await asyncio.to_thread(anbindungen.gmail_postfach_zugang, konto)       # nur, wenn die Person das Lesen eingeschaltet hat
    if zugang is None:
        return None
    zuletzt = await asyncio.to_thread(ablage.neueste_zeit, konto, True)
    seit = ((zuletzt or datetime.now(UTC) - timedelta(days=ERSTER_RUECKBLICK_TAGE)) - timedelta(days=1)).date()
    try:
        roh = await asyncio.to_thread(anbieter.gmail.neue_mails, zugang[0], zugang[1], seit, lambda kennungen: ablage.bekannte(konto, kennungen), HOECHSTENS)
    except anbieter.AnbieterFehler as fehler:
        await asyncio.to_thread(anbindungen.melde_verbindung, konto, ADAPTER, str(fehler))
        raise
    return [als_mail(mail) for mail in roh]


async def _zugang(konto: dict) -> tuple[str, str]:
    zugang = await asyncio.to_thread(anbindungen.gmail_zugang, konto)
    if zugang is None:
        raise ValueError("Gmail ist nicht verbunden oder das App-Passwort gilt nicht mehr")
    return zugang


async def mail_text(konto: dict, fremd_id: str) -> str:
    adresse, passwort = await _zugang(konto)
    return await asyncio.to_thread(anbieter.gmail.mail_text, adresse, passwort, fremd_id)


async def anhang_inhalt(konto: dict, fremd_id: str, name: str) -> bytes:
    adresse, passwort = await _zugang(konto)
    return await asyncio.to_thread(anbieter.gmail.anhang_aus, adresse, passwort, fremd_id, name)


def betreff_fuer(entwurf: dict, bezug: dict | None) -> str:
    """Der Betreff einer Antwort: der des Entwurfs, sonst „Re: …“ der ursprünglichen Mail."""
    if entwurf.get("betreff"):
        return entwurf["betreff"]
    alter = (bezug or {}).get("betreff", "")
    return alter if alter.lower().startswith(("re:", "aw:")) else f"Re: {alter}".strip()


async def sende(konto: dict, entwurf: dict, dateien: list[dict] | None) -> None:
    """Sendet einen freigegebenen Entwurf über Gmail: als Antwort im selben Faden oder als neue Mail."""
    adresse, passwort = await _zugang(konto)
    bezug = await asyncio.to_thread(ablage.nach_fremd_id, konto, entwurf["bezug_fremd_id"]) if entwurf.get("bezug_fremd_id") else None
    nachricht = anbieter.gmail.baue_mail(adresse, entwurf["an"], betreff_fuer(entwurf, bezug), entwurf["text"],
                                         [{"name": d["name"], "typ": d["typ"], "daten": d["daten"]} for d in dateien or []],
                                         antwort_auf=(bezug or {}).get("nachricht_id", ""))
    try:
        await asyncio.to_thread(anbieter.gmail.sende, adresse, passwort, nachricht)
    except anbieter.AnbieterFehler as fehler:
        await asyncio.to_thread(anbindungen.melde_verbindung, konto, ADAPTER, str(fehler))
        raise
