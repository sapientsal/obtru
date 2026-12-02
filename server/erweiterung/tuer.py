"""Die Tür der Chrome-Erweiterung: Seiten im eigenen Chrome der Person öffnen (Entscheidung 043)."""

from server.erweiterung.gespraech import als_text, aus_gespraech, beantworte_aus_worten, starte_aufgabe
from server.erweiterung.leitung import verbunden
from server.erweiterung.wege import router

__all__ = ["als_text", "aus_gespraech", "beantworte_aus_worten", "router", "starte_aufgabe", "verbunden"]
