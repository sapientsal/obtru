"""Die Tür der Portale."""

from server.portale.ablauf import PORTALE, frage, verbunden
from server.portale.gespraech import als_text, aus_gespraech
from server.portale.wege import router

__all__ = ["PORTALE", "als_text", "aus_gespraech", "frage", "router", "verbunden"]
