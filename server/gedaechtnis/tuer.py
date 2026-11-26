"""Die Tür des Gedächtnisses."""

from server.gedaechtnis import ablage, kennenlernen
from server.gedaechtnis.ablage import als_text
from server.gedaechtnis.hintergrund import starte_lernen
from server.gedaechtnis.kennenlernen import EROEFFNUNG
from server.gedaechtnis.wege import router

__all__ = ["EROEFFNUNG", "als_text", "kennenlern_auftrag", "router", "starte_lernen"]


def kennenlern_auftrag(konto: dict) -> str:
    """Die Zusatz-Anweisung für ein Kennenlern-Gespräch mit diesem Konto."""
    return kennenlernen.auftrag(konto["name"], ablage.liste(konto)["ich"])
