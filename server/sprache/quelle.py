"""Woher die Werkzeuge des starken Kopfs im Betrieb ihre Daten holen: aus den Modulen, über deren Türen.

Alles gilt nur für die Person, die gerade spricht. Senden gibt es hier nicht: Ein Entwurf wird angelegt und wartet
unter „Heute“ auf ihr Ja.
"""

import asyncio
from collections.abc import Callable
from datetime import date
from zoneinfo import ZoneInfo

from server.erweiterung import tuer as erweiterung
from server.agenten import tuer as agenten
from server.kern.tuer import grenze_erreicht
from server.post import tuer as post
from server.sprache import frisch

ORT = ZoneInfo("Europe/Berlin")
STAENDE = {"laeuft": "läuft", "fertig": "fertig", "fehler": "gescheitert", "gestoppt": "angehalten"}


def auftragszeile(lauf: dict) -> dict:
    """Ein Lauf eines Agenten, wie der starke Kopf ihn liest: wer, was, Stand und das Wichtigste dazu."""
    name = agenten.AGENTEN.get(lauf["agent"], (lauf["agent"],))[0]
    if lauf["status"] == "laeuft":
        stand = f"läuft seit {lauf['begonnen_am'].astimezone(ORT):%H:%M} Uhr"
        einzelheit = f"gerade: {lauf['schritt']}" if lauf.get("schritt") else ""
    else:
        ende = lauf.get("beendet_am") or lauf["begonnen_am"]
        stand = f"{STAENDE.get(lauf['status'], lauf['status'])} am {ende.astimezone(ORT):%d.%m. um %H:%M} Uhr"
        einzelheit = (lauf.get("fehler") or lauf.get("ergebnis") or "")[:400]
    return {"agent": name, "aufgabe": lauf["aufgabe"], "stand": stand, "einzelheit": einzelheit}


def finde_adresse(kontakte: list[dict], name: str) -> list[dict]:
    """Die Menschen aus dem Postfach, deren Name zu dem gesagten passt (jedes Wort muss vorkommen)."""
    worte = [wort for wort in name.lower().split() if len(wort) > 1]
    passend = [k for k in kontakte if worte and all(wort in k["name"].lower() or wort in k["email"].lower() for wort in worte)]
    return list({k["email"]: k for k in passend}.values())


class Betrieb:
    """Die Quelle im echten Gespräch."""

    def __init__(self, konto: dict, setze_wissen: Callable[[str], None], sprich: Callable[[str], None] | None = None):
        self.konto, self.setze_wissen, self.sprich = konto, setze_wissen, sprich or (lambda _: None)

    async def im_chrome(self, aufgabe: str, website: str) -> str:
        return erweiterung.starte_aufgabe(self.konto, aufgabe, website, self.sprich)

    async def chrome_aufgabe(self) -> str:
        return erweiterung.laufende_aufgabe(self.konto)

    async def postfach_lage(self) -> list[dict]:
        return await asyncio.to_thread(post.postfach_lage, self.konto)

    async def suche_mails(self, worte: str, wer: str, tage: int, ordner: str) -> list[dict]:
        return await asyncio.to_thread(post.suche_mails, self.konto, worte, wer, tage, ordner)

    async def lies_mail(self, mail_id) -> dict | None:
        return await post.lies_mail(self.konto, mail_id)

    async def hole_neu(self) -> tuple[list[str], list[str]]:
        neu, laeuft_noch = await frisch.hole_alles(self.konto, self.setze_wissen)
        return neu, [frisch.NAMEN.get(art, art) for art in laeuft_noch]

    async def termine(self, ab: date, tage: int) -> list[dict]:
        return await asyncio.to_thread(post.termine, self.konto, ab, tage)

    async def auftraege(self) -> list[dict]:
        return [auftragszeile(lauf) for lauf in await asyncio.to_thread(agenten.letzte_laeufe, self.konto, 8)]

    async def verwirf_entwurf(self, an_name: str) -> str:
        verworfen = await asyncio.to_thread(post.verwirf_entwuerfe, self.konto, an_name)
        if not verworfen:
            return "Dazu liegt kein eindeutiger Entwurf da. Frag die Person, an wen der Entwurf geht, den sie verwerfen will."
        return f"Verworfen: {len(verworfen)} Entwurf an {', '.join(dict.fromkeys(verworfen))}. Gesendet wurde nichts." if len(verworfen) == 1 \
            else f"Verworfen: {len(verworfen)} Entwürfe an {', '.join(dict.fromkeys(verworfen))}. Gesendet wurde nichts."

    async def entwirf(self, anlass: str, mail_id, an: list[str], an_name: str) -> str:
        if await asyncio.to_thread(grenze_erreicht, self.konto["firma_id"], "ki_aufrufe"):
            return "Die KI-Aufrufe dieses Monats sind aufgebraucht. Einen Entwurf kann ich gerade nicht schreiben."
        if not await asyncio.to_thread(post.verbunden, self.konto):
            return "Es ist kein Postfach verbunden. Ohne Postfach kann ich keine Mail entwerfen."
        if mail_id is None and not an:
            passend = finde_adresse(await asyncio.to_thread(post.kontakte, self.konto), an_name)
            if not passend:
                return f"Für „{an_name or 'den Empfänger'}“ kenne ich keine Mail-Adresse. Frag die Person danach."
            if len(passend) > 1:
                return "Mehrere passen: " + ", ".join(f"{k['name']} ({k['email']})" for k in passend[:4]) + ". Frag die Person, wer gemeint ist."
            an, an_name = [passend[0]["email"]], passend[0]["name"] or an_name
        try:
            post.entwirf(self.konto, anlass, mail_id, an, an_name)
        except LookupError:
            return "Diese Mail gibt es nicht mehr."
        wem = f" an {an_name}" if an_name else ""
        return f"Der Entwurf{wem} wird geschrieben und liegt gleich unter „Heute“ zum Prüfen. Er geht erst nach dem Ja der Person hinaus."
