"""Die Tür des Gesprächsarchivs."""

from server.archiv.ablage import kurzfassungen, loesche_bezug
from server.archiv.aufnehmen import starte as nimm_auf
from server.archiv.nachschlagen import als_text, aus_gespraech
from server.archiv.wege import router

__all__ = ["als_text", "aus_gespraech", "kurzfassungen", "loesche_bezug", "nimm_auf", "router"]
