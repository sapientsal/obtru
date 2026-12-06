"""Werkzeug „mail_senden“: sendet einen Entwurf über das eigene Postfach. Entstanden als Kopie der Vorlage.

Es führt aus und braucht deshalb immer eine Freigabe. Den Entwurf selbst
hält das Modul post. Hier steht nur, wer sendet und welcher Entwurf.
"""

import asyncio
from uuid import UUID

from server.post import tuer as post
from server.werkzeuge.tuer import Kontext, Werkzeug


def titel(eingabe: dict) -> str:
    betreff = str(eingabe.get("betreff") or "ohne Betreff")[:80]
    return f"Mail an {str(eingabe.get('an') or 'unbekannt')[:80]}: „{betreff}“"


def ausfuehren(kontext: Kontext, eingabe: dict) -> dict:
    """Läuft nach der Freigabe in einem eigenen Faden, deshalb mit eigener Ereignisschleife."""
    konto = {"id": kontext.konto_id, "firma_id": kontext.firma_id}
    return asyncio.run(post.sende_entwurf(konto, UUID(str(eingabe["entwurf"]))))


WERKZEUG = Werkzeug(
    name="mail_senden",
    beschreibung="Sendet einen Mail-Entwurf über das eigene Outlook-Postfach, nach Freigabe.",
    art="ausfuehren",
    braucht_freigabe=True,
    ausfuehren=ausfuehren,
    titel=titel,
)
