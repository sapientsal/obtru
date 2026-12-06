"""Der Taktgeber: schaut regelmäßig, welche Läufe fällig sind, und führt sie aus."""

import asyncio
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from server.auftraege import ablage, plan
from server.kern.tuer import kuerzlich_aktive_konten, protokolliere

ALLE_SEKUNDEN = 60                    # jede Minute: Geplante Mails sollen pünktlich hinausgehen; jeder Lauf kennt seinen eigenen Abstand
ERSTE_NACH_SEKUNDEN = 90
ORT = ZoneInfo("Europe/Berlin")

_aufgabe: asyncio.Task | None = None
_zuletzt: dict[tuple[str, object], float] = {}       # wann ein Takt-Lauf für ein Konto zuletzt begann
_auf_zuruf: set[asyncio.Task] = set()                # Läufe, die jemand sofort wollte und die noch arbeiten
FRISCH_SEKUNDEN = 45                                 # was vor so kurzer Zeit lief, gilt als frisch und läuft nicht noch einmal


async def _fuehre_aus(auftrag: plan.Auftrag, konto: dict, stichtag) -> bool:
    if not await asyncio.to_thread(ablage.beginne, konto, auftrag.art, stichtag):
        return False
    fehler = ""
    try:
        await auftrag.ablauf(konto)
    except Exception as grund:           # Ein Lauf darf den Taktgeber nie anhalten.
        fehler = str(grund)[:300] or type(grund).__name__
        await asyncio.to_thread(protokolliere, konto["firma_id"], "auftraege", auftrag.art, konto["id"], "fehler", None, 0,
                                {"fehler": fehler})
    await asyncio.to_thread(ablage.beende, konto, auftrag.art, stichtag, fehler)
    return True


async def _fuehre_im_takt_aus(auftrag: plan.Taktauftrag, konto: dict, jetzt: float) -> bool:
    """Wiederholte Läufe merken sich nur im Arbeitsspeicher, wann sie zuletzt liefen. Nach einem Neustart laufen sie gleich."""
    marke = (auftrag.art, konto["id"])
    if jetzt - _zuletzt.get(marke, 0) < auftrag.alle_minuten * 60:
        return False
    _zuletzt[marke] = jetzt
    try:
        await auftrag.ablauf(konto)
    except Exception as grund:
        await asyncio.to_thread(protokolliere, konto["firma_id"], "auftraege", auftrag.art, konto["id"], "fehler", None, 0,
                                {"fehler": str(grund)[:300] or type(grund).__name__})
    return True


async def frische_auf(konto: dict, frist_sekunden: float = 25.0, jetzt: float | None = None, beim_start: bool = False) -> dict:
    """Holt für ein Konto sofort alles neu, was sonst im Takt läuft (Postfach, Kalender, Portale …), statt auf die nächste Runde
    zu warten. Wartet höchstens frist_sekunden; was länger braucht, arbeitet im Hintergrund weiter.
    Auf Zuruf läuft alles, was nicht gerade eben lief. beim_start (Beginn eines Gesprächs) schont teure Läufe: Jeder Lauf
    sagt selbst, ab wann er dann wieder dran ist (beim_start_minuten).
    Gibt {gelaufen, laeuft_noch} zurück: die Namen der Läufe."""
    jetzt = jetzt or time.time()
    laeufe: dict[str, asyncio.Task] = {}
    for auftrag in plan.alle_im_takt():
        marke = (auftrag.art, konto["id"])
        if jetzt - _zuletzt.get(marke, 0) < (auftrag.beim_start_minuten * 60 if beim_start else FRISCH_SEKUNDEN):
            continue
        _zuletzt.pop(marke, None)                      # sonst hielte der Takt den Lauf für noch nicht fällig
        laeufe[auftrag.art] = asyncio.get_running_loop().create_task(_fuehre_im_takt_aus(auftrag, konto, jetzt))
    if not laeufe:
        return {"gelaufen": [], "laeuft_noch": []}
    _auf_zuruf.update(laeufe.values())
    for aufgabe in laeufe.values():
        aufgabe.add_done_callback(_auf_zuruf.discard)
    fertig, _ = await asyncio.wait(laeufe.values(), timeout=frist_sekunden)
    return {"gelaufen": [art for art, a in laeufe.items() if a in fertig], "laeuft_noch": [art for art, a in laeufe.items() if a not in fertig]}


async def runde(jetzt: datetime | None = None) -> int:
    """Eine Runde: alles ausführen, was jetzt fällig ist. Gibt zurück, wie viele Läufe begonnen wurden."""
    jetzt = jetzt or datetime.now(ORT)
    faellig = [auftrag for auftrag in plan.alle() if jetzt.hour >= auftrag.ab_stunde]
    im_takt = plan.alle_im_takt()
    if not faellig and not im_takt:
        return 0
    begonnen = 0
    for konto in await asyncio.to_thread(kuerzlich_aktive_konten):
        for auftrag in im_takt:              # zuerst das Häufige, damit der tägliche Lauf frische Daten sieht
            begonnen += await _fuehre_im_takt_aus(auftrag, konto, jetzt.timestamp())
        for auftrag in faellig:
            begonnen += await _fuehre_aus(auftrag, konto, jetzt.date())
    return begonnen


async def _laufe() -> None:
    await asyncio.sleep(ERSTE_NACH_SEKUNDEN)
    while True:
        try:
            await runde()
        except Exception:                # zum Beispiel: Datenbank kurz nicht erreichbar. Die nächste Runde versucht es wieder.
            pass
        await asyncio.sleep(ALLE_SEKUNDEN)


def starte() -> None:
    """Beim Start des Servers. Läuft dann, bis der Server stoppt."""
    global _aufgabe
    if _aufgabe is None or _aufgabe.done():
        _aufgabe = asyncio.get_running_loop().create_task(_laufe())


def stoppe() -> None:
    global _aufgabe
    if _aufgabe is not None:
        _aufgabe.cancel()
        _aufgabe = None
