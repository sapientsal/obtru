"""Die Tür der Portale."""

from server.portale.abholen import hole_ab
from server.portale.ablauf import PORTALE, frage, verbunden
from server.portale.gespraech import als_text, aus_gespraech
from server.portale.wege import router

__all__ = ["PORTALE", "als_text", "aus_gespraech", "frage", "hole_ab", "router", "verbunden"]
