"""Kurze Probe jedes Anbieters: erreichbar, Schlüssel gültig, wie schnell?

Kostet wenige Cent-Bruchteile. Hilft, Fehler zu finden, ohne zu sprechen.
"""

import time
from collections.abc import Awaitable, Callable
from contextlib import aclosing

from server.anbieter import tuer as anbieter

PROBESATZ = "Hallo, ich bin bereit."


async def _miss(probe: Callable[[], Awaitable[str]]) -> dict:
    beginn = time.monotonic()
    try:
        hinweis = await probe()
    except Exception as fehler:
        return {"bereit": False, "fehler": str(fehler)[:300]}
    return {"bereit": True, "sekunden": round(time.monotonic() - beginn, 3), "hinweis": hinweis}


async def _kopf(name: str) -> str:
    """Zeit bis zum ersten Wort."""
    denker = anbieter.baue_denker(name)
    frage = [{"role": "user", "content": "Sag Hallo."}]
    async with aclosing(denker.antworte("Antworte mit genau einem kurzen Satz.", frage)) as strom:
        async for stueck in strom:
            return f"erstes Wort: {stueck.strip()[:40]}"
    return "keine Antwort"


async def _text():
    for stueck in ("Hallo, ", "ich bin ", "bereit."):
        yield stueck


async def _stimme(stimme: str | None, modell: str | None, laufend: bool) -> str:
    """Zeit bis zum ersten Ton."""
    sprecher = await anbieter.baue_sprecher(stimme, modell, laufend)
    zaehler: dict = {}
    async with aclosing(sprecher.sprich(_text(), zaehler)) as toene:
        async for ton in toene:
            marken = "mit Zeitmarken" if zaehler.get("gesprochen") else "ohne Zeitmarken"
            return f"erster Ton: {len(ton)} Bytes, {marken}"
    return "kein Ton"


async def _zuhoeren() -> str:
    zuhoerer = anbieter.baue_zuhoerer(voreilig=True)
    await zuhoerer.verbinde()
    await zuhoerer.schliesse()
    return "verbunden"


async def pruefe_alle(stimme: str | None = None, modell: str | None = None) -> dict:
    ergebnis = {
        "zuhoeren": await _miss(_zuhoeren),
        "sprechen_laufend": await _miss(lambda: _stimme(stimme, modell, True)),
        "sprechen_satzweise": await _miss(lambda: _stimme(stimme, modell, False)),
    }
    for kopf in anbieter.uebersicht()["koepfe"]:
        # Zweimal: Der zweite Wert zeigt die Zeit mit schon offener Verbindung.
        ergebnis[f"kopf_{kopf['name']}"] = await _miss(lambda name=kopf["name"]: _kopf(name))
        ergebnis[f"kopf_{kopf['name']}_warm"] = await _miss(lambda name=kopf["name"]: _kopf(name))
    return ergebnis
