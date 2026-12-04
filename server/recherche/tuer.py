"""Die Tür der Recherche: im Internet nachsehen."""

from server.recherche.gespraech import aus_gespraech, als_text
from server.recherche.suchen import GrenzeErreicht, recherchiere

__all__ = ["GrenzeErreicht", "aus_gespraech", "als_text", "recherchiere"]
