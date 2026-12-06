"""Die Tür der Termine."""

from server.termine.gespraech import aus_gespraech, als_text, lege_vor
from server.termine.kalender import fuehre_aus
from server.termine.wege import router

__all__ = ["aus_gespraech", "als_text", "fuehre_aus", "lege_vor", "router"]
