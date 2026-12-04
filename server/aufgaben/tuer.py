"""Die Tür der Aufgaben."""

from server.aufgaben.briefing import briefing
from server.aufgaben.ablage import als_text, folgen_aus_anrufen, heute, ist_leitung, lege_an, personen, ueberblick, wartet_text
from server.aufgaben.hintergrund import starte_erkennen
from server.aufgaben.planschritte import PLANSCHRITTE
from server.aufgaben.wege import router

__all__ = ["briefing", "PLANSCHRITTE", "als_text", "folgen_aus_anrufen", "heute", "ist_leitung", "lege_an", "personen", "router", "starte_erkennen", "ueberblick", "wartet_text"]
