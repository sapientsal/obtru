"""Die Tür der Hinweise."""

from server.hinweise.ablage import als_text
from server.hinweise.erkennen import erzeuge
from server.hinweise.wege import router

__all__ = ["als_text", "erzeuge", "router"]
