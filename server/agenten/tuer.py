"""Die Tür der Agenten."""

from server.agenten.briefing import briefing
from server.agenten.lauf import AGENTEN, Lauf, lauf
from server.agenten.plan import registriere_schritt
from server.agenten.stopp import als_text, aus_gespraech, stoppe, stoppe_alle
from server.agenten.wege import router

__all__ = ["briefing", "AGENTEN", "Lauf", "als_text", "aus_gespraech", "lauf", "registriere_schritt", "router", "stoppe", "stoppe_alle"]
