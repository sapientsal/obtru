"""Die Tür des Gesprächsarchivs."""

from server.archiv.ablage import hole as lies_gespraech
from server.archiv.ablage import kurzfassungen, loesche_bezug
from server.archiv.ablage import liste as gespraeche
from server.archiv.aufnehmen import starte as nimm_auf
from server.archiv.nachschlagen import als_text, aus_gespraech
from server.archiv.wege import router

__all__ = ["als_text", "aus_gespraech", "gespraeche", "kurzfassungen", "lies_gespraech", "loesche_bezug", "nimm_auf", "router"]
