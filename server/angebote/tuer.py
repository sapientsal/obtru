"""Die Tür der Angebotslisten."""

from server.angebote.abholen import hole_ab
from server.angebote.gespraech import als_text, aus_gespraech
from server.angebote.haendler import lies as lies_haendler
from server.angebote.wege import router

__all__ = ["als_text", "aus_gespraech", "hole_ab", "lies_haendler", "router"]
