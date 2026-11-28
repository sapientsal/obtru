"""Der Schritt „erinnern“ für Pläne aus dem Gespräch: eine Aufgabe mit Datum anlegen."""

import asyncio
from datetime import date

from server.aufgaben.ablage import lege_an


async def erinnern(konto: dict, angaben: dict, umgebung: dict) -> str:
    text = (angaben.get("text") or "").strip()
    if not text:
        raise ValueError("Woran ich erinnern soll, fehlt")
    try:
        wann = date.fromisoformat(angaben.get("wann", ""))
    except ValueError:
        wann = None
    nummer = await asyncio.to_thread(lege_an, konto, text[:200], None, wann, "aufgabe", "gesagt")
    if nummer is None:
        raise ValueError("Du hast schon zu viele offene Aufgaben")
    return f"Aufgabe „{text[:80]}“ angelegt" + (f", fällig am {wann:%d.%m.}" if wann else "")


PLANSCHRITTE = [("erinnern", "an etwas erinnern, als Aufgabe mit Datum", "text, wann", erinnern)]
