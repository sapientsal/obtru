"""Seiten öffnen im Gespräch: Der Gesprächskopf sagt „Ich öffne dir ADRESSE.“, das Programm öffnet (Entscheidung 043).

Mit gekoppelter Erweiterung geht die Seite im Obtru-Tab des eigenen Chrome auf. Ist Chrome zu, wartet der Auftrag.
Ohne Erweiterung legt die App die Seite als Link zum Antippen hin. Welche Adressen erlaubt sind, prüft adressen.py.
"""

import asyncio
import logging
import re
from collections.abc import Callable

from server.erweiterung import ablage, adressen, leitung

OEFFNEN = re.compile(r"^\W*ich öffne dir\s+(\S+)", re.IGNORECASE)
log = logging.getLogger(__name__)
_laufend: set = set()


async def oeffne(konto: dict, adresse: str, sprich: Callable[[str], None], zeige: Callable[[dict], None]) -> str:
    """Öffnet die Seite auf dem besten Weg und sagt, was geschah. Gibt zurück: geoeffnet, wartet, link oder fehler."""
    name = adressen.bereich(adresse)
    if not await asyncio.to_thread(ablage.geraete, konto):
        zeige({"art": "seite", "adresse": adresse, "name": name})
        sprich(f"Die Seite {name} liegt als Link im Gespräch bereit. Sag das kurz, und dass sie mit der Chrome-Erweiterung von Obtru "
               "(unter Anbindungen) direkt aufgeht.")
        return "link"
    stand = await leitung.oeffne(konto, adresse)
    if stand == "geoeffnet":
        sprich(f"Die Seite {name} ist jetzt in Chrome offen. Sag das kurz. Lesen oder dort klicken kannst du noch nicht.")
        return stand
    zeige({"art": "seite", "adresse": adresse, "name": name})
    sprich(f"Chrome ist gerade nicht verbunden. Die Seite {name} geht auf, sobald Chrome offen ist, und liegt als Link im Gespräch. Sag das kurz."
           if stand == "wartet" else f"Chrome konnte {name} nicht öffnen. Der Link liegt im Gespräch. Sag das kurz.")
    return stand


def aus_gespraech(konto: dict, antwort: str, sprich: Callable[[str], None], zeige: Callable[[dict], None]) -> bool:
    """Erkennt „Ich öffne dir ADRESSE.“ und öffnet im Hintergrund. Muss in laufender Server-Arbeit gerufen werden."""
    treffer = OEFFNEN.match(antwort)
    if not treffer:
        return False
    adresse = adressen.bereinige(treffer.group(1))
    if adresse is None:
        sprich("Diese Adresse kann ich nicht öffnen. Ich öffne nur normale, öffentliche Websites. Sag das kurz und frag nach der genauen Adresse.")
        return True

    async def sicher() -> None:
        try:
            await oeffne(konto, adresse, sprich, zeige)
        except Exception:
            log.exception("Seite ließ sich nicht öffnen")
            sprich("Das Öffnen hat gerade nicht geklappt. Sag das kurz.")

    aufgabe = asyncio.get_running_loop().create_task(sicher())
    _laufend.add(aufgabe)
    aufgabe.add_done_callback(_laufend.discard)
    return True


def als_text(konto: dict) -> str:
    """Für das Wissen des Gesprächskopfs: dass er Websites öffnen kann und wie."""
    return ("Websites öffnen: Will die Person, dass du eine Website öffnest (etwa „öffne Porsche“, „mach mal Airbnb auf“), beginne deine "
            "Antwort genau mit „Ich öffne dir ADRESSE.“, mit der Adresse der Seite an der Stelle von ADRESSE (etwa porsche.com), und sag "
            "sonst nichts. Kennst du die Adresse nicht sicher, frag kurz nach. Auf der Seite lesen oder klicken kannst du noch nicht; will "
            "die Person wissen, was dort steht, sieh im Internet nach.")
