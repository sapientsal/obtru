"""Rückfragen an die Person, während Obtru im Browser arbeitet (Entscheidung 043, Scheibe 4).

Eine Aufgabe hält an und wartet: auf ein Ja (art ja), auf eine Auskunft (art text) oder darauf, dass die Person selbst
etwas tut, etwa sich anmeldet (art uebergabe). Beantwortet wird in der Seitenleiste, in der App oder im Gespräch.
Je Person ist höchstens eine Rückfrage offen. Der Stand liegt nur im Speicher dieses Servers.
"""

import asyncio
from uuid import UUID, uuid4

ARTEN = ("ja", "text", "uebergabe")
FRIST_SEKUNDEN = 600.0
_offen: dict[UUID, dict] = {}                         # konto_id → die offene Rückfrage


def offene(konto: dict) -> dict | None:
    """Die offene Rückfrage der Person: {id, art, text, bereich}."""
    frage = _offen.get(konto["id"])
    return {k: frage[k] for k in ("id", "art", "text", "bereich")} if frage else None


async def stelle(konto: dict, art: str, text: str, bereich: str = "", frist: float | None = None) -> str | None:
    """Stellt die Rückfrage und wartet auf die Antwort. None, wenn niemand antwortet oder die Aufgabe abgebrochen wird."""
    if art not in ARTEN:
        raise ValueError(f"Diese Art Rückfrage gibt es nicht: {art}")
    wartet = asyncio.get_running_loop().create_future()
    alte = _offen.get(konto["id"])
    if alte and not alte["wartet"].done():
        alte["wartet"].set_result(None)               # eine neue Rückfrage löst die alte ab
    _offen[konto["id"]] = eigene = {"id": str(uuid4()), "art": art, "text": " ".join(text.split())[:600], "bereich": bereich, "wartet": wartet}
    try:
        return await asyncio.wait_for(wartet, frist or FRIST_SEKUNDEN)
    except TimeoutError:
        return None
    finally:
        if _offen.get(konto["id"]) is eigene:
            _offen.pop(konto["id"], None)


def antworte(konto: dict, wert: str, nummer: str = "") -> bool:
    """Die Person antwortet. wert: „ja“, „nein“, „ja_immer“ (auf dieser Website nicht mehr fragen) oder ihr Text.
    nummer: die Kennung der Rückfrage; leer heißt die gerade offene (im Gespräch)."""
    frage = _offen.get(konto["id"])
    if not frage or frage["wartet"].done() or (nummer and nummer != frage["id"]):
        return False
    wert = " ".join(wert.split())[:500]
    if frage["art"] != "text" and wert not in ("ja", "nein", "ja_immer"):
        return False
    frage["wartet"].set_result(wert)
    return True
