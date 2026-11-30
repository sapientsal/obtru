"""Die Tür für Mails und Termine."""

from server.post.briefing import briefing
from server.anbindungen import tuer as anbindungen
from server.post import ablage, entwuerfe, gmailfach, google_termine, senden
from server.post.google_termine import gleiche_ab as gleiche_google_ab
from server.post.google_termine import starte as starte_google_abgleich
from server.post.abruf import ADAPTER, rufe_ab, starte_abruf
from server.post.entwerfen import starte_aus_gespraech as starte_entwuerfe_aus_gespraech
from server.post.senden import sende as sende_entwurf
from server.post.ueberblick import als_text
from server.post.ueberblick import fuer as ueberblick
from server.post.wege import router

__all__ = ["briefing", "als_text", "gleiche_google_ab", "kontakte", "starte_google_abgleich", "termine", "bei_trennen", "router", "rufe_ab", "sende_entwurf", "starte_abruf", "starte_entwuerfe_aus_gespraech",
           "ueberblick", "verbunden"]


def bei_trennen(konto: dict, adapter: str) -> None:
    """Wird das Postfach getrennt, verschwindet alles, was daraus gelesen wurde."""
    if adapter == ADAPTER:
        for entwurf in entwuerfe.liste(konto):          # offene Freigaben dazu gleich mit verwerfen
            senden.verwirf(konto, entwurf["id"])
        ablage.loesche_alles(konto)
    elif adapter in (gmailfach.ADAPTER, "gmail_postfach"):       # Gmail getrennt, oder das Lesen des Postfachs ausgeschaltet
        ablage.loesche_gmail(konto)
    elif adapter == google_termine.ADAPTER:
        google_termine.bei_trennen(konto)


def termine(konto: dict, von, tage: int = 1) -> list[dict]:
    """Die Termine aus dem verbundenen Kalender ab einem Tag (deutsche Zeit, ohne Zeitzone gespeichert)."""
    return ablage.termine(konto, von, tage)


def kontakte(konto: dict) -> list[dict]:
    """Menschen aus dem eigenen Postfach: Name und Adresse."""
    return entwuerfe.kontakte(konto)


def verbunden(konto: dict) -> bool:
    return ADAPTER in anbindungen.verbindungen(konto) or gmailfach.an(konto)
