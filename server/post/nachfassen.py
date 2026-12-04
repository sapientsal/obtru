"""Nachfassen als Vorgang über mehrere Tage.

Bei jedem Abruf des Postfachs schaut Obtru auf die laufenden Vorgänge:
- Kam eine Antwort, ist der Vorgang erledigt. Ein noch offener Nachfass-Entwurf wird verworfen.
- Ist die Frist um, entwirft Obtru ein Nachfassen und legt es zur Freigabe. Gesendet wird erst nach dem Ja.
- Wurde das Nachfassen gesendet, beginnt die Frist neu. Wurde es verworfen, zählt der Versuch trotzdem.
- Nach den erlaubten Versuchen hört Obtru auf und vermerkt das. Das Mitdenken sieht es.
"""

import asyncio
from datetime import date, datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from server.kern.tuer import protokolliere
from server.post import entwerfen, entwuerfe, senden, vorgaenge

ORT = ZoneInfo("Europe/Berlin")


def heute() -> date:
    return datetime.now(ORT).date()


def im_blick_aus_mail(konto: dict, mail_id: UUID, frist_tage: int = vorgaenge.FRIST_TAGE) -> UUID | None:
    """Eine eigene gesendete Mail im Blick behalten. Gibt None zurück, wenn es sie nicht gibt oder sie schon im Blick ist."""
    mail = entwuerfe.bezugsmail(konto, mail_id)
    if mail is None or mail["ordner"] != "gesendet":
        raise LookupError("Im Blick behalten geht nur bei einer eigenen gesendeten Mail")
    return vorgaenge.lege_an(konto, mail["faden"], mail["betreff"], list(mail["an"]), ", ".join(mail["an"][:3]), mail["zeit"], frist_tage)


def im_blick_nach_senden(konto: dict, entwurf: dict) -> UUID | None:
    """Nach dem Senden eines Entwurfs mit Häkchen „im Blick behalten“, oder eines Nachfass-Entwurfs."""
    if entwurf.get("vorgang_id"):
        vorgang = vorgaenge.hole(konto, entwurf["vorgang_id"])
        if vorgang and vorgang["status"] == "entwurf":
            jetzt = datetime.now(ORT)
            vorgaenge.setze(konto, vorgang["id"], f"Nachgefasst ({vorgang['versuche'] + 1}. Mal)", status="wartet", seit=jetzt,
                            versuche=vorgang["versuche"] + 1, entwurf_id=None,
                            faellig_am=vorgaenge.plus_werktage(jetzt.date(), vorgang["frist_tage"]))
        return entwurf["vorgang_id"]
    if not entwurf.get("im_blick"):
        return None
    bezug = entwuerfe.bezugsmail(konto, entwurf["bezug_mail_id"]) if entwurf.get("bezug_mail_id") else None
    return vorgaenge.lege_an(konto, bezug["faden"] if bezug else "", entwurf["betreff"], list(entwurf["an"]),
                             entwurf["an_name"] or ", ".join(entwurf["an"][:3]), datetime.now(ORT))


def beende(konto: dict, vorgang_id: UUID) -> bool:
    """Die Person will den Vorgang nicht mehr verfolgen. Ein offener Nachfass-Entwurf wird verworfen."""
    vorgang = vorgaenge.hole(konto, vorgang_id)
    if vorgang is None or vorgang["status"] not in ("wartet", "entwurf"):
        return False
    if vorgang["entwurf_id"]:
        senden.verwirf(konto, vorgang["entwurf_id"])
    vorgaenge.setze(konto, vorgang_id, "Von dir beendet", status="beendet", entwurf_id=None, abgeschlossen_am=datetime.now(ORT))
    return True


def _schritt(konto: dict, vorgang: dict, tag: date) -> UUID | None:
    """Ein Vorgang einen Schritt weiter. Gibt einen neu angelegten Nachfass-Entwurf zurück, der noch geschrieben werden muss."""
    if not vorgang["faden"]:
        faden = vorgaenge.finde_faden(konto, vorgang["betreff"], list(vorgang["an"]), vorgang["seit"])
        if not faden:
            return None                                   # die gesendete Mail ist noch nicht abgerufen
        vorgaenge.setze(konto, vorgang["id"], faden=faden)
        vorgang = {**vorgang, "faden": faden}
    antwort = vorgaenge.antwort_seit(konto, vorgang["faden"], vorgang["seit"])
    if antwort:
        if vorgang["entwurf_id"]:
            senden.verwirf(konto, vorgang["entwurf_id"])
        vorgaenge.setze(konto, vorgang["id"], f"Antwort von {antwort['von_name'] or antwort['von_email']}", status="erledigt",
                        entwurf_id=None, abgeschlossen_am=datetime.now(ORT))
        return None
    if vorgang["status"] == "entwurf":
        entwurf = entwuerfe.hole(konto, vorgang["entwurf_id"]) if vorgang["entwurf_id"] else None
        if entwurf is None:                                # verworfen: der Versuch zählt, die Frist beginnt neu
            vorgaenge.setze(konto, vorgang["id"], "Nachfassen verworfen", status="wartet", entwurf_id=None, versuche=vorgang["versuche"] + 1,
                            seit=datetime.now(ORT), faellig_am=vorgaenge.plus_werktage(tag, vorgang["frist_tage"]))
        return None
    if tag < vorgang["faellig_am"]:
        return None
    if vorgang["versuche"] >= vorgang["hoechstens"]:
        vorgaenge.setze(konto, vorgang["id"], f"Keine Antwort nach {vorgang['versuche']}-mal Nachfassen. Ich höre hier auf.",
                        status="beendet", abgeschlossen_am=datetime.now(ORT))
        return None
    eigene = vorgaenge.letzte_eigene(konto, vorgang["faden"])
    if eigene is None:
        return None
    tage = (tag - vorgang["seit"].astimezone(ORT).date()).days
    anlass = (f"Freundlich nachfassen ({vorgang['versuche'] + 1}. Mal): Seit {tage} Tagen kam keine Antwort. Kurz an das Anliegen "
              "erinnern und um eine Rückmeldung bitten. Keine Vorwürfe, nichts Neues zusagen.")
    entwurf_id = entwerfen.bereite_vor(konto, anlass, eigene["id"], art="nachfassen")
    entwuerfe.gehoert_zu(konto, entwurf_id, vorgang["id"])
    vorgaenge.setze(konto, vorgang["id"], "Nachfassen vorbereitet, wartet auf dein Ja", status="entwurf", entwurf_id=entwurf_id)
    return entwurf_id


async def pruefe(konto: dict, tag: date | None = None) -> int:
    """Alle laufenden Vorgänge einen Schritt weiter. Gibt zurück, wie viele Nachfass-Entwürfe neu entstanden."""
    tag = tag or heute()
    neu = 0
    for vorgang in await asyncio.to_thread(vorgaenge.laufende, konto):
        try:
            entwurf_id = await asyncio.to_thread(_schritt, konto, vorgang, tag)
        except Exception as fehler:                         # ein Vorgang darf die anderen nicht aufhalten
            await asyncio.to_thread(protokolliere, konto["firma_id"], "post", "nachfassen", konto["id"], "fehler", None, 0,
                                    {"vorgang": str(vorgang["id"]), "fehler": str(fehler)[:300]})
            continue
        if entwurf_id:
            entwerfen.starte_schreiben(konto, entwurf_id)
            neu += 1
    return neu


# Verdrahtung: Senden und Erkennen kennen dieses Modul nicht, damit keine Schleife beim Laden entsteht.
senden.nach_dem_senden = im_blick_nach_senden
entwerfen.beobachte = im_blick_aus_mail
