"""Gmail als Postfach: neue Mails holen, den Text und Anhänge einer Mail lesen, antworten und neu schreiben (Entscheidung 042).

Verbunden wird Gmail unter Anbindungen mit einem App-Passwort. Gmail-Mails stehen in derselben Tabelle wie Outlook-Mails und
tragen die Kennung „gmail:…“. Bei mehreren Gmail-Postfächern (Entscheidung 044) hängt an den Mails der weiteren ein Kürzel. Gesendet wird wie überall nur nach dem Ja der Person; das prüfen die Freigaben, nicht dieses Modul.
"""

import asyncio
from datetime import UTC, datetime, timedelta

from server.anbieter import tuer as anbieter
from server.anbindungen import tuer as anbindungen
from server.post import ablage, faecher

ADAPTER = "gmail"
ERSTER_RUECKBLICK_TAGE = 14
HOECHSTENS = 150


def an(konto: dict) -> bool:
    """Ob Gmail als Postfach dient: verbunden, und die Person hat das Lesen eingeschaltet (bei mindestens einem Gmail)."""
    return any(fach["adapter"] == ADAPTER for fach in faecher.alle(konto))


def ist(fremd_id: str | None) -> bool:
    """Ob eine Mail aus Gmail stammt."""
    return bool(fremd_id) and fremd_id.startswith("gmail:")


def roh(fremd_id: str) -> str:
    """Die Kennung, wie Gmail sie kennt: ohne das Kürzel, das Mails aus einem weiteren Postfach bei uns tragen."""
    return fremd_id.split("@", 1)[0]


def als_mail(roh: dict) -> dict:
    """Aus der Form des Gmail-Adapters wird die Form, in der die Post Mails bewertet und speichert."""
    return {"fremd_id": roh["kennung"], "ordner": roh["ordner"], "faden": roh["faden"][:200], "betreff": roh["betreff"].strip(),
            "von_name": roh["von_name"], "von_email": roh["von_email"], "an": roh["an"], "zeit": roh["zeit"].isoformat(),
            "vorschau": " ".join(roh["text"].split())[:300], "nachricht_id": roh["message_id"].strip()[:400],
            "anhaenge": [{"fremd_id": a["name"], "name": a["name"], "typ": a["typ"], "groesse": a["groesse"]} for a in roh["anhaenge"][:20]]}


async def neue(konto: dict, fach: dict) -> list[dict]:
    """Neue Mails aus Eingang und Gesendet eines Gmail-Postfachs. Fehler stehen danach an der Verbindung."""
    zugang = await asyncio.to_thread(anbindungen.gmail_postfach_zugang, konto, fach["fach"])       # nur, wenn die Person das Lesen eingeschaltet hat
    if zugang is None:
        return []
    kuerzel = faecher.kuerzel(fach)
    zuletzt = await asyncio.to_thread(ablage.neueste_zeit, konto, fach["id"])
    seit = ((zuletzt or datetime.now(UTC) - timedelta(days=ERSTER_RUECKBLICK_TAGE)) - timedelta(days=1)).date()

    def bekannte(kennungen: list[str]) -> set[str]:
        return {roh(eine) for eine in ablage.bekannte(konto, [kennung + kuerzel for kennung in kennungen])}

    try:
        gefunden = await asyncio.to_thread(anbieter.gmail.neue_mails, zugang[0], zugang[1], seit, bekannte, HOECHSTENS)
    except anbieter.AnbieterFehler as fehler:
        await asyncio.to_thread(anbindungen.melde_verbindung, konto, ADAPTER, str(fehler), False, fach["fach"])
        raise
    return [{**mail, "fremd_id": mail["fremd_id"] + kuerzel} for mail in map(als_mail, gefunden)]


async def _zugang(konto: dict, fach: dict | None) -> tuple[tuple[str, str], str]:
    """Adresse und App-Passwort des Gmail-Postfachs, dazu sein Fach. Ohne Angabe das Haupt-Gmail."""
    kennung = fach["fach"] if fach else ""
    zugang = await asyncio.to_thread(anbindungen.gmail_zugang, konto, kennung)
    if zugang is None:
        raise ValueError("Gmail ist nicht verbunden oder das App-Passwort gilt nicht mehr")
    return zugang, kennung


async def _fach_der_mail(konto: dict, fremd_id: str) -> dict | None:
    return await asyncio.to_thread(lambda: faecher.fuer_mail(konto, ablage.nach_fremd_id(konto, fremd_id) or {"fremd_id": fremd_id}))


async def mail_text(konto: dict, fremd_id: str) -> str:
    (adresse, passwort), _ = await _zugang(konto, await _fach_der_mail(konto, fremd_id))
    return await asyncio.to_thread(anbieter.gmail.mail_text, adresse, passwort, roh(fremd_id))


async def anhang_inhalt(konto: dict, fremd_id: str, name: str) -> bytes:
    (adresse, passwort), _ = await _zugang(konto, await _fach_der_mail(konto, fremd_id))
    return await asyncio.to_thread(anbieter.gmail.anhang_aus, adresse, passwort, roh(fremd_id), name)


def betreff_fuer(entwurf: dict, bezug: dict | None) -> str:
    """Der Betreff einer Antwort: der des Entwurfs, sonst „Re: …“ der ursprünglichen Mail."""
    if entwurf.get("betreff"):
        return entwurf["betreff"]
    alter = (bezug or {}).get("betreff", "")
    return alter if alter.lower().startswith(("re:", "aw:")) else f"Re: {alter}".strip()


async def sende(konto: dict, entwurf: dict, dateien: list[dict] | None, fach: dict | None = None, gestaltet: dict | None = None) -> None:
    """Sendet einen freigegebenen Entwurf über Gmail: als Antwort im selben Faden oder als neue Mail. fach: aus welchem
    Gmail-Postfach, ohne Angabe aus dem Haupt-Gmail."""
    (adresse, passwort), kennung = await _zugang(konto, fach)
    bezug = await asyncio.to_thread(ablage.nach_fremd_id, konto, entwurf["bezug_fremd_id"]) if entwurf.get("bezug_fremd_id") else None
    nachricht = anbieter.gmail.baue_mail(adresse, entwurf["an"], betreff_fuer(entwurf, bezug), entwurf["text"],
                                         [{"name": d["name"], "typ": d["typ"], "daten": d["daten"]} for d in dateien or []],
                                         antwort_auf=(bezug or {}).get("nachricht_id", ""), gestaltet=gestaltet)
    try:
        await asyncio.to_thread(anbieter.gmail.sende, adresse, passwort, nachricht)
    except anbieter.AnbieterFehler as fehler:
        await asyncio.to_thread(anbindungen.melde_verbindung, konto, ADAPTER, str(fehler), False, kennung)
        raise
