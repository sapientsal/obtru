"""Die Tür der Aufgaben."""

from server.aufgaben.ablage import als_text, heute, lege_an, personen, wartet_text
from server.aufgaben.hintergrund import starte_erkennen
from server.aufgaben.wege import router

__all__ = ["als_text", "heute", "lege_an", "personen", "router", "starte_erkennen", "wartet_text"]
