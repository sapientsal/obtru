"""Die Tür der Anbindungen."""

from server.anbindungen.ablage import eingeschaltete, ist_an
from server.anbindungen.gmail import postfach_zugang as gmail_postfach_zugang
from server.anbindungen.gmail import zugang as gmail_zugang
from server.anbindungen.google_kalender import zugang as google_kalender_zugang
from server.anbindungen.outlook import zugang as outlook_zugang
from server.anbindungen.verbindung import marken as verbindungs_marken
from server.anbindungen.verbindung import melde as melde_verbindung
from server.anbindungen.verbindung import postfach, postfaecher
from server.anbindungen.verbindung import setze_marken as setze_verbindungs_marken
from server.anbindungen.verbindung import speichere as speichere_verbindung
from server.anbindungen.verbindung import trenne as trenne_verbindung
from server.anbindungen.verbindung import stand as verbindungen
from server.anbindungen.wege import bei_trennen, bei_verbinden, router

__all__ = ["bei_trennen", "bei_verbinden", "eingeschaltete", "gmail_postfach_zugang", "gmail_zugang", "google_kalender_zugang", "ist_an", "melde_verbindung", "outlook_zugang", "postfach", "postfaecher", "router", "setze_verbindungs_marken",
           "speichere_verbindung", "trenne_verbindung", "verbindungen", "verbindungs_marken"]
