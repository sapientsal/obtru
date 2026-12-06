"""Werkzeug „termin_eintragen“: trägt einen Terminvorschlag in den verbundenen Kalender ein. Entstanden als Kopie der Vorlage.

Es führt aus und braucht deshalb immer eine Freigabe. Den Vorschlag hält das Modul termine.
"""

import asyncio
from uuid import UUID

from server.termine import tuer as termine
from server.werkzeuge.tuer import Kontext, Werkzeug

WORT = {"anlegen": "Termin eintragen", "aendern": "Termin ändern", "absagen": "Termin absagen"}


def titel(eingabe: dict) -> str:
    mit = eingabe.get("teilnehmer") or []
    return (f"{WORT.get(str(eingabe.get('aktion')), 'Termin')}: „{str(eingabe.get('titel') or '')[:80]}“, {str(eingabe.get('wann') or '')[:60]}"
            + (f", Einladung an {', '.join(map(str, mit[:3]))}" if mit else ""))


def ausfuehren(kontext: Kontext, eingabe: dict) -> dict:
    """Läuft nach der Freigabe in einem eigenen Faden, deshalb mit eigener Ereignisschleife."""
    konto = {"id": kontext.konto_id, "firma_id": kontext.firma_id}
    return asyncio.run(termine.fuehre_aus(konto, UUID(str(eingabe["vorschlag"]))))


WERKZEUG = Werkzeug(
    name="termin_eintragen",
    beschreibung="Trägt einen Termin in den verbundenen Kalender ein, ändert oder sagt ihn ab, nach Freigabe.",
    art="ausfuehren",
    braucht_freigabe=True,
    ausfuehren=ausfuehren,
    titel=titel,
)
