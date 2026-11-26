"""Die Tür der Aufgaben."""

from server.aufgaben.ablage import als_text
from server.aufgaben.hintergrund import starte_erkennen
from server.aufgaben.wege import router

__all__ = ["als_text", "router", "starte_erkennen"]
