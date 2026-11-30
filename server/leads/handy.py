"""Handynummern über einen Datenanbieter (Entscheidung 041, Schritt 7). Ausgeschaltet, bis Test und Rechtsprüfung durch sind.

Eingeschaltet wird es nur in der Umgebung des Servers, also von Obtru selbst und nicht von einem Kunden:
OBTRU_HANDYNUMMERN=ja und der Schlüssel des Anbieters (FULLENRICH_API_KEY). Gefragt wird nie von selbst, nur nach einem Tipp
der Person, für genau eine zuständige Person, deren Name auf der Website ihrer Firma geprüft wurde. Wer auf der Sperrliste
steht, wird nicht nachgefragt. Jede Anfrage steht im Protokoll; die Nummer trägt ihre Herkunft („Datenanbieter“), damit die
Person sie beim ersten Gespräch nennen kann. Wie oft der Anbieter trifft, zählt zahlen() für den Test aus 041.
"""

import asyncio
import logging
import os
import re
from uuid import UUID

from server.anbieter import tuer as anbieter
from server.kern.tuer import buche_verbrauch, firmen_verbindung, protokolliere, system_verbindung
from server.leads import anrufe, funde

ANBIETER = "FullEnrich"
KOSTEN_TEXT = "etwa 0,55 € je gefundener Nummer"
KOSTEN_MIKRO = 600_000                 # je gefundener Nummer, aus den Angaben des Anbieters geschätzt (041), nicht an einer Rechnung geprüft
WARTEN_SEKUNDEN, VERSUCHE = 6.0, 20    # so lange wartet Obtru auf die Antwort des Anbieters (zwei Minuten)
_TITEL = re.compile(r"\b(dr|prof|dipl|ing|mag|mba|herr|frau)\b\.?(-ing\.?)?", re.IGNORECASE)
log = logging.getLogger(__name__)
_laufend: set = set()


class NichtMoeglich(Exception):
    """Die Nachfrage ist nicht erlaubt oder nicht möglich. Die Meldung kann man der Person zeigen."""


def freigegeben() -> bool:
    return os.environ.get("OBTRU_HANDYNUMMERN", "").strip().lower() == "ja" and anbieter.fullenrich.bereit()


def stand() -> dict:
    return {"an": freigegeben(), "kosten": KOSTEN_TEXT, "anbieter": ANBIETER}


def namensteile(name: str) -> tuple[str, str]:
    """Vor- und Nachname ohne Titel, etwa „Dr.-Ing. Maria Muster-Schmidt“ → („Maria“, „Muster-Schmidt“)."""
    teile = _TITEL.sub(" ", name).replace(",", " ").split()
    return (teile[0], " ".join(teile[1:])) if len(teile) >= 2 else ("", "")


def _person(konto: dict, kontakt_id: UUID) -> tuple[dict, dict] | None:
    for fund in funde.liste(konto):
        for person in fund["kontakte"]:
            if person["id"] == kontakt_id:
                return fund, person
    return None


def _setze(konto: dict, kontakt_id: UUID, stand_: str, nummer: str = "") -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("UPDATE lead_kontakte SET handy_stand = %s, handy = %s, handy_am = now() WHERE id = %s AND konto_id = %s",
                           (stand_, nummer[:40], kontakt_id, konto["id"]))


def pruefe(konto: dict, kontakt_id: UUID) -> tuple[dict, dict]:
    """Ob für diese Person nachgefragt werden darf. Gibt Fund und Person zurück oder wirft NichtMoeglich."""
    if not freigegeben():
        raise NichtMoeglich("Handynummern sind noch nicht freigeschaltet. Das kommt erst nach dem Test und der Rechtsprüfung.")
    gefunden = _person(konto, kontakt_id)
    if gefunden is None:
        raise NichtMoeglich("Diese Person gibt es nicht (mehr).")
    fund, person = gefunden
    if not person["name_geprueft"] or not all(namensteile(person["name"])):
        raise NichtMoeglich("Der Name dieser Person ist nicht auf der Website ihrer Firma geprüft. Für sie frage ich keine Handynummer an.")
    if person["handy_stand"] in ("laeuft", "gefunden"):
        raise NichtMoeglich("Für diese Person wurde schon nachgefragt.")
    if fund["anruf_stand"] == "gesperrt" or anrufe.ist_gesperrt(konto, fund["schluessel"]):
        raise NichtMoeglich(f"{fund['name']} steht auf der Sperrliste.")
    return fund, person


async def suche(konto: dict, fund: dict, person: dict) -> str:
    """Fragt den Anbieter und wartet auf die Antwort. Gibt den Stand zurück: gefunden, nichts oder fehler."""
    vorname, nachname = namensteile(person["name"])
    wie, nummer = "nichts", ""
    try:
        kennung = await anbieter.fullenrich.starte(vorname, nachname, fund["website"], fund["name"])
        for _ in range(VERSUCHE):
            nummern = await anbieter.fullenrich.ergebnis(kennung)
            if nummern is not None:
                wie, nummer = ("gefunden", nummern[0]) if nummern else ("nichts", "")
                break
            await asyncio.sleep(WARTEN_SEKUNDEN)
        else:
            wie = "fehler"
    except anbieter.AnbieterFehler:
        log.exception("Handynummer ließ sich nicht nachfragen")
        wie = "fehler"
    await asyncio.to_thread(_setze, konto, person["id"], wie, nummer)
    kosten = KOSTEN_MIKRO if wie == "gefunden" else 0
    if kosten:
        await asyncio.to_thread(buche_verbrauch, konto["firma_id"], kosten_mikro=kosten)
    await asyncio.to_thread(protokolliere, konto["firma_id"], "leads", "handynummer_angefragt", konto["id"], kosten_mikro=kosten,
                            einzelheiten={"anbieter": ANBIETER, "fund": str(fund["id"]), "ergebnis": wie})
    return wie


def starte(konto: dict, kontakt_id: UUID) -> None:
    """Prüft, ob es erlaubt ist, und fragt dann im Hintergrund nach. Muss in laufender Server-Arbeit gerufen werden."""
    fund, person = pruefe(konto, kontakt_id)
    _setze(konto, kontakt_id, "laeuft")
    aufgabe = asyncio.get_running_loop().create_task(suche(konto, fund, person))
    _laufend.add(aufgabe)
    aufgabe.add_done_callback(_laufend.discard)


def halte_an() -> int:
    """Beim Start des Servers: Eine Nachfrage, die lief, endete mit dem Neustart."""
    with system_verbindung() as verbindung:
        return verbindung.execute("UPDATE lead_kontakte SET handy_stand = 'fehler' WHERE handy_stand = 'laeuft'").rowcount


def zahlen(konto: dict) -> dict:
    """Für den Test aus 041: wie oft in dieser Firma nachgefragt wurde und wie oft es eine Nummer gab (aus dem Protokoll)."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = verbindung.execute("SELECT count(*) AS gefragt, count(*) FILTER (WHERE einzelheiten->>'ergebnis' = 'gefunden') AS gefunden "
                                   "FROM protokoll WHERE modul = 'leads' AND aktion = 'handynummer_angefragt'").fetchone()
    return {"gefragt": zeile["gefragt"], "gefunden": zeile["gefunden"]}
