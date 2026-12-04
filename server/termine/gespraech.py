"""Termine im Gespräch: Der Gesprächskopf sagt „Ich lege dir den Termin hin.“, das Programm macht daraus einen Vorschlag.

Eingetragen wird erst nach dem Ja (Werkzeug „termin_eintragen“). Ohne verbundenen Kalender liegt der
Termin als Datei bereit. Obtru liest den Vorschlag vor und warnt vor Überschneidungen.
"""

import asyncio
import logging
import re
from collections.abc import Callable
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from server.gedaechtnis import tuer as gedaechtnis
from server.kern.tuer import berechne_kosten, buche_verbrauch, grenze_erreicht, protokolliere
from server.post import tuer as post
from server.termine import ablage, kalender, verstehen
from server.werkzeuge import tuer as werkzeuge

ORT = ZoneInfo("Europe/Berlin")
ANLEGEN = re.compile(r"^\s*Ich lege dir den Termin hin", re.IGNORECASE)
WERKZEUG = "termin_eintragen"
WOCHENTAGE = ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag")
WORT = {"anlegen": "Neuer Termin", "aendern": "Geändert", "absagen": "Absagen"}
log = logging.getLogger(__name__)
_laufend: set = set()


def wann(v: dict) -> str:
    """Etwa „Freitag, 4.12., 10:00 bis 11:00 Uhr“ oder „Freitag, 4.12., ganztägig“."""
    tag = f"{WOCHENTAGE[v['beginn'].weekday()]}, {v['beginn'].day}.{v['beginn'].month}."
    return f"{tag}, ganztägig" if v["ganztag"] else f"{tag}, {v['beginn']:%H:%M} bis {v['ende']:%H:%M} Uhr"


def satz(v: dict, ohne_adresse: list[str]) -> str:
    """Was Obtru zum Vorschlag sagt."""
    teile = [f"{WORT[v['aktion']]}: {v['titel']}, {wann(v)}."]
    if v["teilnehmer"]:
        teile.append(f"Einladung an {', '.join(v['teilnehmer'])}.")
    if ohne_adresse:
        teile.append(f"Für {', '.join(ohne_adresse)} habe ich keine Adresse, {'er bekommt' if len(ohne_adresse) == 1 else 'sie bekommen'} keine Einladung.")
    for t in v["ueberschneidungen"][:2]:
        teile.append(f"Achtung, das überschneidet sich mit „{t['titel']}“ um {t['beginn'][11:16]}.")
    teile.append("Ohne verbundenen Kalender liegt er unter Heute als Datei für deinen Kalender bereit." if v["kalender"] == "datei"
                 else "Tippe auf Ja, dann trage ich ihn ein.")
    return " ".join(teile)


def beantrage(konto: dict, vorschlag: dict) -> None:
    """Stellt den Vorschlag zur Freigabe. Der Titel sagt genau, was im Kalender geschieht."""
    antwort = werkzeuge.rufe_auf(konto, WERKZEUG, {"vorschlag": str(vorschlag["id"]), "aktion": vorschlag["aktion"],
                                                   "titel": vorschlag["titel"], "wann": wann(vorschlag), "teilnehmer": list(vorschlag["teilnehmer"])})
    ablage.setze_freigabe(konto, vorschlag["id"], antwort["freigabe_id"])


async def schlage_vor(konto: dict, gesagt: list[str], sprich: Callable[[str], None], zeige: Callable[[dict], None]) -> dict | None:
    if await asyncio.to_thread(grenze_erreicht, konto["firma_id"], "ki_aufrufe"):
        sprich("Die KI-Aufrufe dieses Monats sind aufgebraucht, den Termin kann ich gerade nicht vorbereiten.")
        return None
    jetzt = datetime.now(ORT).replace(tzinfo=None)
    kommende = await asyncio.to_thread(kalender.kommende, konto, jetzt)
    kontakte = await asyncio.to_thread(post.kontakte, konto)
    lektionen = await asyncio.to_thread(gedaechtnis.lektionen, konto)
    (wunsch, rueckfrage), verbrauch = await verstehen.verstehe(gesagt, kommende, kontakte, jetzt, lektionen)
    kosten = berechne_kosten({"denken": verbrauch, "sprechen": {}})
    await asyncio.to_thread(buche_verbrauch, konto["firma_id"], ki_aufrufe=1, kosten_mikro=kosten["summe"])
    if wunsch is None:
        sprich(rueckfrage)
        return None
    art = await asyncio.to_thread(kalender.welcher, konto)
    if art == "datei" and wunsch["aktion"] != "anlegen":
        sprich("Ohne verbundenen Kalender kann ich bestehende Termine nicht ändern. Verbinde deinen Kalender unter Anbindungen.")
        return None
    vorschlag = await asyncio.to_thread(ablage.lege_an, konto, wunsch, art, await asyncio.to_thread(kalender.ueberschneidungen, konto, wunsch))
    if art != "datei":
        await asyncio.to_thread(beantrage, konto, vorschlag)
    await asyncio.to_thread(protokolliere, konto["firma_id"], "termine", "vorgeschlagen", konto["id"], kosten_mikro=kosten["summe"],
                            einzelheiten={"aktion": vorschlag["aktion"], "kalender": art})
    sprich(satz(vorschlag, wunsch["teilnehmer_namen"] if not wunsch["teilnehmer"] else []))
    zeige({"art": "termin", "vorschlag": str(vorschlag["id"])})
    return vorschlag


async def lege_vor(konto: dict, titel: str, beginn: datetime, minuten: int = 30, notiz: str = "") -> dict:
    """Ein anderer Bereich schlägt einen neuen Termin vor (etwa der Rückruf aus einem Anruf). Eingetragen wird erst nach dem Ja;
    ohne verbundenen Kalender liegt er als Datei bereit. beginn in deutscher Zeit, ohne Zeitzone."""
    beginn = beginn.replace(tzinfo=None, second=0, microsecond=0)
    wunsch = {"aktion": "anlegen", "titel": " ".join(titel.split())[:200] or "Termin", "beginn": beginn, "ende": beginn + timedelta(minutes=max(15, min(minuten, 480))),
              "ganztag": False, "ort": "", "notiz": notiz.strip()[:2000], "teilnehmer": [], "bezug_fremd_id": "", "bezug_titel": ""}
    art = await asyncio.to_thread(kalender.welcher, konto)
    vorschlag = await asyncio.to_thread(ablage.lege_an, konto, wunsch, art, await asyncio.to_thread(kalender.ueberschneidungen, konto, wunsch))
    if art != "datei":
        await asyncio.to_thread(beantrage, konto, vorschlag)
    await asyncio.to_thread(protokolliere, konto["firma_id"], "termine", "vorgeschlagen", konto["id"], einzelheiten={"aktion": "anlegen", "kalender": art, "aus": "bereich"})
    return vorschlag


async def _sicher(konto: dict, gesagt: list[str], sprich, zeige) -> None:
    try:
        await schlage_vor(konto, gesagt, sprich, zeige)
    except Exception:
        log.exception("Terminvorschlag gescheitert")
        sprich("Den Termin konnte ich gerade nicht vorbereiten. Versuch es bitte noch einmal.")


def aus_gespraech(konto: dict, antwort: str, gesagt: list[str], sprich: Callable[[str], None], zeige: Callable[[dict], None]) -> bool:
    """Erkennt „Ich lege dir den Termin hin.“ und bereitet den Vorschlag im Hintergrund vor."""
    if not ANLEGEN.match(antwort):
        return False
    aufgabe = asyncio.get_running_loop().create_task(_sicher(konto, [t for t in gesagt if t.strip()], sprich, zeige))
    _laufend.add(aufgabe)
    aufgabe.add_done_callback(_laufend.discard)
    return True


def als_text(konto: dict) -> str:
    """Für das Wissen des Gesprächskopfs: dass er Termine vorbereiten kann und wohin sie gehen."""
    art = kalender.welcher(konto)
    offen = [v for v in ablage.liste(konto) if v["status"] == "wartet"]
    wo = {"outlook": "Ihr Kalender: Outlook.", "google": "Ihr Kalender: Google Kalender."}.get(art) \
        or "Sie hat keinen Kalender verbunden: Neue Termine liegen als Datei für ihren Kalender bereit."
    zeilen = ["Termine: Will die Person einen Termin anlegen, verschieben oder absagen, beginne deine Antwort genau mit "
              "„Ich lege dir den Termin hin.“ und sag sonst nichts dazu. Obtru liest ihr den Vorschlag gleich vor. Eingetragen wird erst "
              f"nach ihrem Ja. {wo}"]
    zeilen += [f"- wartet auf ihr Ja: {WORT[v['aktion']]} „{v['titel']}“, {wann(v)}" for v in offen[:5]]
    return "\n".join(zeilen)
