"""Die Tür der Chrome-Erweiterung: Seiten im eigenen Chrome der Person öffnen (Entscheidung 043)."""

from server.erweiterung.gespraech import als_text, aus_gespraech, beantworte_aus_worten, starte_aufgabe
from server.erweiterung.leitung import verbunden
from server.erweiterung.orte import liste as _orte
from server.erweiterung.orte import namen as _namen
from server.erweiterung.wege import router

def bekannte_websites(konto: dict) -> list[str]:
    """Wie die Websites heißen, auf denen Obtru für die Person schon war: für die Spracherkennung."""
    return _namen(_orte(konto))


from server.erweiterung.aufgaben import laufende as laufende_aufgabe

__all__ = ["bekannte_websites", "laufende_aufgabe", "als_text", "aus_gespraech", "beantworte_aus_worten", "router", "starte_aufgabe", "verbunden"]
