"""Welche Anbieter es gibt, welche eingerichtet sind, und wie man sie baut."""

import os

from server.anbieter import elevenlabs
from server.anbieter.claude import ClaudeDenker
from server.anbieter.deepgram import DeepgramZuhoerer
from server.anbieter.form import AnbieterFehler, Denker, Sprecher, Zuhoerer
from server.anbieter.openai_kopf import OpenAIDenker

KOEPFE = {"claude": ("ANTHROPIC_API_KEY", ClaudeDenker), "openai": ("OPENAI_API_KEY", OpenAIDenker)}
SCHLUESSEL = {"zuhoeren": "DEEPGRAM_API_KEY", "sprechen": "ELEVENLABS_API_KEY"}


def _da(name: str) -> bool:
    return bool(os.environ.get(name, "").strip())


def uebersicht() -> dict:
    """Was eingerichtet ist. Verrät nie einen Schlüssel, nur ob er da ist."""
    return {
        "zuhoeren": {"anbieter": "deepgram", "bereit": _da(SCHLUESSEL["zuhoeren"])},
        "sprechen": {"anbieter": "elevenlabs", "bereit": _da(SCHLUESSEL["sprechen"]),
                     "modelle": list(elevenlabs.MODELLE)},
        "koepfe": [{"name": name, "bereit": _da(schluessel)} for name, (schluessel, _) in KOEPFE.items()],
    }


def baue_zuhoerer(voreilig: bool, schwelle_ende: float | None = None,
                  schwelle_frueh: float | None = None) -> Zuhoerer:
    return DeepgramZuhoerer(voreilig, schwelle_ende, schwelle_frueh)


def baue_denker(name: str) -> Denker:
    if name not in KOEPFE:
        raise AnbieterFehler(f"Unbekannter Gesprächskopf: {name}")
    schluessel, bauart = KOEPFE[name]
    if not _da(schluessel):
        raise AnbieterFehler(f"{schluessel} fehlt")
    return bauart()


async def baue_sprecher(stimme: str | None, modell: str | None, laufend: bool = True) -> Sprecher:
    stimme = stimme or os.environ.get("ELEVENLABS_STIMME", "").strip()
    if not stimme:
        auswahl = await elevenlabs.stimmen()
        if not auswahl:
            raise AnbieterFehler("Im ElevenLabs-Konto ist keine Stimme vorhanden")
        stimme = auswahl[0]["id"]
    bauart = elevenlabs.ElevenLabsSprecher if laufend else elevenlabs.ElevenLabsSatzSprecher
    return bauart(stimme, modell or elevenlabs.MODELLE[0])
