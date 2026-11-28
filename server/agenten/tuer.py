"""Die Tür der Agenten."""

from server.agenten.lauf import AGENTEN, Lauf, lauf
from server.agenten.wege import router

__all__ = ["AGENTEN", "Lauf", "lauf", "router"]
