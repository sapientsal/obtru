"""Der Taktgeber: schaut regelmäßig, welche Läufe fällig sind, und führt sie aus."""

import asyncio
from datetime import datetime
from zoneinfo import ZoneInfo

from server.auftraege import ablage, plan
from server.kern.tuer import kuerzlich_aktive_konten, protokolliere

ALLE_SEKUNDEN = 300
ERSTE_NACH_SEKUNDEN = 90
ORT = ZoneInfo("Europe/Berlin")

_aufgabe: asyncio.Task | None = None
_zuletzt: dict[tuple[str, object], float] = {}       # wann ein Takt-Lauf für ein Konto zuletzt begann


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
