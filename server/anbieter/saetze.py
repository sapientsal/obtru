"""Teilt die entstehende Antwort in Sätze, damit die Stimme früh anfangen kann."""

import re
from collections.abc import AsyncIterator
from contextlib import aclosing

SATZENDE = re.compile(r"[.!?…:](?=\s)")
KOMMA = re.compile(r"[,;](?=\s)")
MIN_ERSTES_STUECK = 24


def schneide(puffer: str, erstes: bool) -> tuple[str | None, str]:
    """Gibt (fertiges Stück, Rest) zurück, oder (None, puffer), wenn noch nichts fertig ist.

    Das allererste Stück darf schon an einem Komma enden, damit der erste Ton
    schneller kommt. Danach wird nur an Satzenden geteilt, das klingt natürlicher.
    """
    treffer = SATZENDE.search(puffer)
    if treffer is None and erstes:
        treffer = next((t for t in KOMMA.finditer(puffer) if t.end() >= MIN_ERSTES_STUECK), None)
    if treffer is None:
        return None, puffer
    return puffer[: treffer.end()].strip(), puffer[treffer.end():].lstrip()


async def in_saetze(stuecke: AsyncIterator[str]) -> AsyncIterator[str]:
    puffer, erstes = "", True
    async with aclosing(stuecke) as strom:
        async for stueck in strom:
            puffer += stueck
            while True:
                fertig, puffer = schneide(puffer, erstes)
                if fertig is None:
                    break
                if fertig:
                    yield fertig
                    erstes = False
    if puffer.strip():
        yield puffer.strip()
