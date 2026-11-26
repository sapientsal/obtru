"""Stimmen-Probe: Wie gut trennt der Mitschreiber deutsche Stimmen?

Ein kurzes Gespräch wird mit mehreren künstlichen Stimmen erzeugt und dem
Mitschreiber vorgespielt. Danach wird Wort für Wort verglichen, ob er die
richtige Stimme erkannt hat. Künstliche Stimmen ohne Raumhall sind der
einfache Fall: Ein echtes Meeting am Tisch ist schwerer.
"""

import asyncio
import re
from collections import Counter
from difflib import SequenceMatcher

from server.anbieter import tuer as anbieter
from server.meetings.mithoeren import Aufnahme

GESPRAECH = [
    (0, "Guten Morgen zusammen. Lasst uns kurz die Woche durchgehen."),
    (1, "Gern. Bei mir ist die Datenübernahme fast fertig, es fehlen noch zwei Listen."),
    (0, "Gut. Dann machen wir erst die Datenübernahme fertig und danach die neuen Funktionen."),
    (2, "Einverstanden. Ich schicke bis Freitag die Preisliste an alle Vertriebspartner."),
    (1, "Ich würde vorschlagen, dass neue Partner in der ersten Woche einen Paten bekommen."),
    (0, "Gute Idee. Kannst du bis Mittwoch aufschreiben, wie das aussehen könnte?"),
    (1, "Mache ich."),
    (2, "Eine Frage noch: Wer kümmert sich um den Raum für die Schulung im Dezember?"),
    (0, "Das übernehme ich. Sonst noch etwas?"),
    (2, "Nein, von mir nicht."),
    (1, "Von mir auch nicht. Danke."),
]
PAUSE_SEKUNDEN = 0.5
STUECK_SEKUNDEN = 0.1
GLEICHZEITIG = 4


def woerter(text: str) -> list[str]:
    return re.findall(r"[a-zäöüß0-9]+", text.lower())


def vergleiche(erwartet: list[tuple[int, str]], erkannt: list[tuple[int, str]]) -> dict:
    """Vergleicht Wort für Wort, ob die erkannte Stimme zur richtigen Person passt."""
    soll = [(person, wort) for person, text in erwartet for wort in woerter(text)]
    ist = [(stimme, wort) for stimme, text in erkannt for wort in woerter(text)]
    paare = [(soll[a + nr][0], ist[b + nr][0])
             for a, b, laenge in SequenceMatcher(None, [w for _, w in soll], [w for _, w in ist], autojunk=False).get_matching_blocks()
             for nr in range(laenge)]
    zuordnung = {stimme: Counter(person for person, s in paare if s == stimme).most_common(1)[0][0]
                 for stimme in {s for _, s in paare}}
    richtig = sum(zuordnung[stimme] == person for person, stimme in paare)
    return {
        "personen": len({person for person, _ in erwartet}), "stimmen_erkannt": len({stimme for stimme, _ in erkannt}),
        "woerter": len(soll), "woerter_erkannt": len(paare), "richtige_stimme": richtig,
        "anteil_richtig": round(richtig / len(paare), 3) if paare else 0.0,
    }


async def _ton(stimme: str, text: str) -> tuple[bytes, int]:
    sprecher = await anbieter.baue_sprecher(stimme, None, False)

    async def stuecke():
        yield text

    return b"".join([teil async for teil in sprecher.sprich(stuecke())]), sprecher.abtastrate


async def pruefe(tempo: float = 1.0) -> dict:
    """Erzeugt das Gespräch, spielt es dem Mitschreiber vor und wertet aus. Kostet wenige Cent.

    tempo: 1 heißt so schnell wie gesprochen (wie im echten Meeting), größer heißt schneller vorgespielt.
    Zum Vergleich wird dieselbe Aufnahme auch am Stück ausgewertet.
    """
    alle = await anbieter.stimmen()
    auswahl = alle[:3]
    if len(auswahl) < 2:
        raise anbieter.AnbieterFehler("Für die Probe braucht das ElevenLabs-Konto mindestens zwei Stimmen")
    erwartet = [(person % len(auswahl), text) for person, text in GESPRAECH]
    schranke = asyncio.Semaphore(GLEICHZEITIG)        # der Stimmen-Anbieter erlaubt nur wenige Anfragen zugleich

    async def einer(person: int, text: str) -> tuple[bytes, int]:
        async with schranke:
            return await _ton(auswahl[person]["id"], text)

    toene = await asyncio.gather(*(einer(person, text) for person, text in erwartet))
    abtastrate = toene[0][1]
    pause = b"\x00\x00" * int(abtastrate * PAUSE_SEKUNDEN)
    alles = pause.join(ton for ton, _ in toene) + pause * 2
    schritt = int(abtastrate * STUECK_SEKUNDEN) * 2

    mitschreiber = anbieter.baue_mitschreiber(abtastrate)
    await mitschreiber.verbinde()
    erkannt: list[tuple[int, str]] = []

    async def lies() -> None:
        async for stueck in mitschreiber.stuecke():
            if stueck.fertig:
                erkannt.append((stueck.stimme, stueck.text))

    leser = asyncio.create_task(lies())
    try:
        for anfang in range(0, len(alles), schritt):
            await mitschreiber.sende(alles[anfang:anfang + schritt])
            await asyncio.sleep(STUECK_SEKUNDEN / max(tempo, 0.5))
        await mitschreiber.beende()
        await asyncio.wait_for(leser, timeout=30)
    finally:
        leser.cancel()
        await mitschreiber.schliesse()
    aufnahme = Aufnahme(abtastrate)             # derselbe Weg wie nach einem echten Meeting: als Datei hochladen
    try:
        aufnahme.schreibe(alles)
        aufnahme.schliesse()
        am_stueck = [(stueck.stimme, stueck.text) for stueck in await anbieter.schreibe_datei_mit(aufnahme.pfad)]
    finally:
        aufnahme.loesche()
    zeilen = lambda stuecke: [{"stimme": stimme, "text": text} for stimme, text in stuecke]      # noqa: E731
    return {
        "sekunden_ton": round(len(alles) / 2 / abtastrate, 1), "tempo": tempo,
        "stimmen": [{"name": stimme.get("name", ""), "sprache": stimme.get("sprache", "")} for stimme in auswahl],
        "live": {**vergleiche(erwartet, erkannt), "mitschrift": zeilen(erkannt)},
        "am_stueck": {**vergleiche(erwartet, am_stueck), "mitschrift": zeilen(am_stueck)},
    }
