"""Was aus einem Anruf folgt, vorbereiten (Entscheidung 049): der Termin mit Uhrzeit als Vorschlag, die zugesagte Mail als Entwurf.

Beides wartet danach auf das Ja der Person: Der Termin wird erst dann eingetragen, die Mail erst dann gesendet.
Aufgaben ohne Uhrzeit kommen wie bei Meetings über die Freigabe der Punkte.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from server.kern.tuer import protokolliere
from server.post import tuer as post
from server.termine import tuer as termine

ORT = ZoneInfo("Europe/Berlin")
HOECHSTENS_JE_ART = 2
VORAUS_TAGE = 120
log = logging.getLogger(__name__)


def adresse(schritt: dict, kontakte: list[dict]) -> str:
    """An wen die Mail geht: die im Gespräch gesagte Adresse, sonst genau ein Kontakt aus dem Postfach mit diesem Namen."""
    if schritt["an_email"]:
        return schritt["an_email"]
    name = schritt["an_name"].lower().replace("herr ", "").replace("frau ", "").strip()
    treffer = {k["email"].lower() for k in kontakte if name and len(name) >= 3 and name in str(k.get("name", "")).lower()}
    return treffer.pop() if len(treffer) == 1 else ""


async def lege_an(konto: dict, auswertung: dict, jetzt: datetime | None = None) -> list[dict]:
    """Bereitet zu den Folgeschritten Termin-Vorschläge und Mail-Entwürfe vor. Gibt die Folgeschritte zurück, je mit
    „angelegt“ (termin, entwurf oder leer) und einem Hinweis, wenn etwas nicht ging. Wirft nie."""
    jetzt = jetzt or datetime.now(ORT).replace(tzinfo=None)
    kunde, zahl = auswertung.get("kunde") or "dem Kunden", {"termin": 0, "mail": 0}
    schritte = [dict(schritt) for schritt in auswertung.get("folgeschritte", [])]
    hat_post = await asyncio.to_thread(post.verbunden, konto)
    kontakte = await asyncio.to_thread(post.kontakte, konto) if hat_post else []
    for schritt in schritte:
        art = schritt["art"]
        if art not in zahl or zahl[art] >= HOECHSTENS_JE_ART:
            continue
        try:
            if art == "termin":
                beginn = datetime.fromisoformat(schritt["wann"])
                if not jetzt < beginn < jetzt + timedelta(days=VORAUS_TAGE):
                    schritt["hinweis"] = "Der Zeitpunkt liegt nicht in der Zukunft. Leg den Termin bitte selbst an."
                    continue
                await termine.lege_vor(konto, schritt["text"], beginn, schritt["dauer_minuten"], f"Aus dem Anruf mit {kunde}.")
                schritt["angelegt"] = "termin"
            else:
                if not hat_post:
                    schritt["hinweis"] = "Kein Postfach verbunden. Verbinde es unter Anbindungen, dann entwerfe ich solche Mails."
                    continue
                an = adresse(schritt, kontakte)
                anlass = f"Nach meinem Telefonat mit {kunde}: {schritt['text']} Zusammenhang des Gesprächs: {auswertung.get('zusammenfassung', '')}"[:1500]
                post.entwirf(konto, anlass, None, [an] if an else [], schritt["an_name"] or kunde)      # stößt das Schreiben im Hintergrund an
                schritt["angelegt"] = "entwurf"
                schritt["hinweis"] = "" if an else "Ich kenne die Adresse nicht. Trag sie im Entwurf ein."
            zahl[art] += 1
        except Exception:
            log.exception("Folgeschritt aus dem Anruf ließ sich nicht vorbereiten")
            schritt["hinweis"] = "Das konnte ich nicht vorbereiten."
    if zahl["termin"] or zahl["mail"]:
        await asyncio.to_thread(protokolliere, konto["firma_id"], "anrufe", "folgeschritte", konto["id"], einzelheiten={"termine": zahl["termin"], "entwuerfe": zahl["mail"]})
    return schritte
