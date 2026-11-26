"""Die Tür für Mails und Termine."""

from server.post import ablage
from server.post.abruf import ADAPTER, rufe_ab, starte_abruf
from server.post.ueberblick import als_text
from server.post.ueberblick import fuer as ueberblick
from server.post.wege import router

__all__ = ["als_text", "bei_trennen", "router", "rufe_ab", "starte_abruf", "ueberblick"]


def bei_trennen(konto: dict, adapter: str) -> None:
    """Wird das Postfach getrennt, verschwindet alles, was daraus gelesen wurde."""
    if adapter == ADAPTER:
        ablage.loesche_alles(konto)
