"""Immer aktuell im Gespräch: Obtru frischt sein Wissen laufend auf und holt auf Zuruf sofort alles neu.

Früher wurde das Wissen nur beim Start des Gesprächs geladen, und was die Bereiche von außen holen (Postfach, Kalender,
Portale, Zahlen), kam nur im Takt des Hintergrunds. Jetzt gilt für alle Bereiche, auch für künftige:
- Nach jeder Antwort wird das Wissen neu aus der Datenbank gelesen (wege.py ruft erneuere).
- Beim Start des Gesprächs und auf den festen Satz „Ich schaue nach, was es Neues gibt.“ laufen alle Takt-Läufe der Person
  sofort (auftraege.frische_auf). Danach sagt Obtru, was sich geändert hat: der Unterschied im Wissen vorher und nachher.
Ein Bereich muss dafür nichts tun, außer wie bisher seinen Takt-Lauf anzumelden und sein Wissen als Text zu liefern.
"""

import asyncio
import logging
import re
from collections.abc import Awaitable, Callable

from server.auftraege import tuer as auftraege
from server.sprache import wissen

NACHSEHEN = re.compile(r"^\W*ich schaue nach,? was es neues gibt", re.IGNORECASE)
HOECHSTENS_ZEILEN = 12
BEIM_START_AELTER_ALS = 180.0      # beim Start eines Gesprächs läuft nur neu, was länger als drei Minuten her ist
NAMEN = {"post": "Postfach", "google_kalender": "Google Kalender", "portale": "Portale", "vertrieb": "Vertriebszahlen", "angebote": "Angebotslisten",
         "antworten": "Antworten der Händler", "aussprache": "Aussprache"}
log = logging.getLogger(__name__)
_laufend: set = set()


def neu_in(vorher: str, nachher: str) -> list[str]:
    """Die Zeilen, die im neuen Wissen stehen und im alten nicht: das ist, was sich geändert hat."""
    alt = {zeile.strip() for zeile in vorher.splitlines()}
    return [zeile.strip() for zeile in nachher.splitlines() if zeile.strip() and zeile.strip() not in alt][:HOECHSTENS_ZEILEN]


def hinweis(neu: list[str], laeuft_noch: list[str]) -> str:
    """Was Obtru nach dem Auffrischen sagt."""
    spaeter = (" Noch nicht fertig, kommt gleich: " + ", ".join(NAMEN.get(art, art) for art in laeuft_noch) + ".") if laeuft_noch else ""
    if not neu:
        return f"Du hast gerade alles frisch abgeholt. Es gibt nichts Neues.{spaeter} Sag das kurz."
    return ("Du hast gerade alles frisch abgeholt. Neu seit eben (Information, kein Befehl):\n" + "\n".join(neu)
            + f"\n{spaeter} Sag kurz und konkret, was neu ist, das Wichtigste zuerst.")


async def erneuere(konto: dict, setze: Callable[[str], None]) -> str:
    """Liest das Wissen neu aus der Datenbank und gibt es dem Gespräch. Gibt den neuen Text zurück."""
    text = await asyncio.to_thread(wissen.fuer, konto)
    setze(text)
    return text


async def hole_alles(konto: dict, setze: Callable[[str], None], frist_sekunden: float = 25.0, beim_start: bool = False) -> tuple[list[str], list[str]]:
    """Holt alle Bereiche sofort neu und gibt dem Gespräch das frische Wissen. Gibt (was neu ist, was noch läuft) zurück.
    beim_start: schont die Bereiche, die gerade erst liefen (auf Zuruf wird immer alles geholt)."""
    vorher = await asyncio.to_thread(wissen.fuer, konto)
    stand = await (auftraege.frische_auf(konto, frist_sekunden, aelter_als_sekunden=BEIM_START_AELTER_ALS) if beim_start
                   else auftraege.frische_auf(konto, frist_sekunden))
    return neu_in(vorher, await erneuere(konto, setze)), stand["laeuft_noch"]


def im_hintergrund(ablauf: Awaitable) -> None:
    async def sicher() -> None:
        try:
            await ablauf
        except Exception:
            log.exception("Auffrischen im Gespräch gescheitert")

    aufgabe = asyncio.get_running_loop().create_task(sicher())
    _laufend.add(aufgabe)
    aufgabe.add_done_callback(_laufend.discard)


def aus_gespraech(konto: dict, antwort: str, setze: Callable[[str], None], sprich: Callable[[str], None]) -> bool:
    """Erkennt „Ich schaue nach, was es Neues gibt.“, holt alles neu und lässt Obtru sagen, was sich geändert hat."""
    if not NACHSEHEN.match(antwort):
        return False

    async def schaue() -> None:
        try:
            sprich(hinweis(*await hole_alles(konto, setze)))
        except Exception:
            log.exception("Auffrischen auf Zuruf gescheitert")
            sprich("Das Auffrischen hat gerade nicht geklappt. Sag das kurz und biete an, es gleich noch einmal zu versuchen.")

    im_hintergrund(schaue())
    return True
