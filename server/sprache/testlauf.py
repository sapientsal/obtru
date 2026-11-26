"""Ein Testlauf: Jede Aufnahme wird dem Gespräch vorgespielt, als würde gerade gesprochen.

So bekommt jede Einstellung genau dieselben Sätze, und die Zeiten sind vergleichbar.
"""

import asyncio
import time
from difflib import SequenceMatcher
from uuid import UUID

from psycopg.types.json import Jsonb

from server.anbieter import tuer as anbieter
from server.kern.tuer import firmen_verbindung
from server.sprache import anweisung, lage, testsaetze
from server.sprache.gespraech import Gespraech
from server.sprache.messung import Messung, auswertung

STUECK_BYTES = 2560            # 80 Millisekunden Ton
STUECK_SEKUNDEN = 0.08
MAX_WARTEN_SEKUNDEN = 14.0
VERALTET_MINUTEN = 20
_laufend: set[asyncio.Task] = set()


def verstanden(gesagt: str, gehoert: str) -> float:
    """Wie gut der erkannte Text zum eingesprochenen Satz passt, 0 bis 1."""
    def glatt(text: str) -> str:
        return "".join(zeichen for zeichen in text.lower() if zeichen.isalnum() or zeichen == " ").strip()
    return round(SequenceMatcher(None, glatt(gesagt), glatt(gehoert)).ratio(), 2)


async def spiele_satz(ton: bytes, einstellungen: dict, auftrag: str, schlafe=asyncio.sleep) -> dict:
    """Spielt eine Aufnahme in ein frisches Gespräch und gibt den Bericht der Antwort zurück."""
    voreilig = bool(einstellungen.get("voreilig", True))
    denker = anbieter.baue_denker(str(einstellungen.get("kopf") or "claude"))
    sprecher = await anbieter.baue_sprecher(einstellungen.get("stimme") or None, einstellungen.get("modell") or None,
                                            bool(einstellungen.get("laufend", True)))
    zuhoerer = anbieter.baue_zuhoerer(voreilig, einstellungen.get("schwelleEnde"), einstellungen.get("schwelleFrueh"))
    await zuhoerer.verbinde()
    berichte: list[dict] = []
    fertig = asyncio.Event()

    async def bei_antwort(bericht: dict) -> None:
        berichte.append(bericht)
        fertig.set()

    async def nichts(_) -> None:
        return None

    ablauf = Gespraech(zuhoerer, denker, sprecher, auftrag, sende_ton=nichts, melde=nichts,
                       bei_antwort=bei_antwort, voreilig=voreilig)
    aufgabe = asyncio.create_task(ablauf.laufe())
    try:
        for anfang in range(0, len(ton), STUECK_BYTES):
            await ablauf.ton(ton[anfang:anfang + STUECK_BYTES])
            await schlafe(STUECK_SEKUNDEN)
        stille, ende = bytes(STUECK_BYTES), time.monotonic() + MAX_WARTEN_SEKUNDEN
        while not fertig.is_set() and time.monotonic() < ende:
            await zuhoerer.sende(stille)     # Stille zählt nicht als Sprechen
            await schlafe(STUECK_SEKUNDEN)
    finally:
        await zuhoerer.schliesse()
        aufgabe.cancel()
        try:
            await aufgabe
        except (asyncio.CancelledError, Exception):
            pass
    return berichte[0] if berichte else {"fehler": "Keine Antwort innerhalb der Wartezeit", "schritte": {}}


def _speichere(konto: dict, lauf_id: UUID, ergebnisse: list[dict], status: str) -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("UPDATE sprach_testlaeufe SET ergebnisse = %s, status = %s WHERE id = %s",
                           (Jsonb(ergebnisse), status, lauf_id))


async def fuehre_aus(konto: dict, lauf_id: UUID, einstellungen: dict, aufnahmen: list[tuple[dict, bytes]]) -> None:
    auftrag = anweisung.baue(konto["name"], await asyncio.to_thread(lage.lies, konto))
    ergebnisse: list[dict] = []
    status = "fertig"
    try:
        for satz, ton in aufnahmen:
            try:
                bericht = await spiele_satz(ton, einstellungen, auftrag)
            except Exception as fehler:
                bericht = {"fehler": str(fehler), "schritte": {}}
            ergebnisse.append({
                "nr": satz["nr"], "text": satz["text"], "erwartet": satz["erwartet"],
                "gehoert": bericht.get("frage", ""), "antwort": bericht.get("antwort", ""),
                "verstanden": verstanden(satz["text"], bericht.get("frage", "")),
                "schritte": bericht.get("schritte", {}), "fehler": bericht.get("fehler", ""),
                "vorbereitet": bericht.get("vorbereitet", False),
            })
            await asyncio.to_thread(_speichere, konto, lauf_id, ergebnisse, "laeuft")
    except asyncio.CancelledError:
        status = "abgebrochen"
        raise
    finally:
        await asyncio.shield(asyncio.to_thread(_speichere, konto, lauf_id, ergebnisse, status))


def zusammenfassung(ergebnisse: list[dict]) -> dict:
    messungen = [Messung(0.0, erster_ton=e["schritte"].get("antwortzeit"))
                 for e in ergebnisse if e.get("schritte", {}).get("antwortzeit") is not None]
    werte = auswertung(messungen)
    werte["anzahl"] = len(ergebnisse)
    werte["verstanden"] = round(sum(e["verstanden"] for e in ergebnisse) / len(ergebnisse), 2) if ergebnisse else None
    werte["fehler"] = sum(bool(e.get("fehler")) for e in ergebnisse)
    return werte


def starte(konto: dict, einstellungen: dict) -> UUID:
    """Legt einen Testlauf an und lässt ihn im Hintergrund laufen."""
    aufnahmen = [(satz, ton) for satz in testsaetze.saetze()
                 if (ton := testsaetze.lies_aufnahme(konto, satz["nr"])) is not None]
    if not aufnahmen:
        raise ValueError("Es ist noch kein Satz eingesprochen")
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        if verbindung.execute(
            "SELECT 1 FROM sprach_testlaeufe WHERE konto_id = %s AND status = 'laeuft' "
            "AND erstellt_am > now() - make_interval(mins => %s)", (konto["id"], VERALTET_MINUTEN)).fetchone():
            raise ValueError("Es läuft schon ein Test")
        lauf_id = verbindung.execute(
            "INSERT INTO sprach_testlaeufe (firma_id, konto_id, einstellungen, anzahl) VALUES (%s, %s, %s, %s) RETURNING id",
            (konto["firma_id"], konto["id"], Jsonb(einstellungen), len(aufnahmen))).fetchone()["id"]
    aufgabe = asyncio.get_running_loop().create_task(fuehre_aus(konto, lauf_id, einstellungen, aufnahmen))
    _laufend.add(aufgabe)
    aufgabe.add_done_callback(_laufend.discard)
    return lauf_id


def liste(konto: dict) -> list[dict]:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeilen = verbindung.execute(
            "SELECT id, status, einstellungen, ergebnisse, anzahl, erstellt_am, "
            "erstellt_am < now() - make_interval(mins => %s) AS veraltet FROM sprach_testlaeufe "
            "WHERE konto_id = %s ORDER BY erstellt_am DESC LIMIT 20", (VERALTET_MINUTEN, konto["id"])).fetchall()
    return [{
        "id": zeile["id"], "erstellt_am": zeile["erstellt_am"], "einstellungen": zeile["einstellungen"],
        "status": "abgebrochen" if zeile["status"] == "laeuft" and zeile["veraltet"] else zeile["status"],
        "geplant": zeile["anzahl"], "ergebnisse": zeile["ergebnisse"],
        "zusammenfassung": zusammenfassung(zeile["ergebnisse"]),
    } for zeile in zeilen]
