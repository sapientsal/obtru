"""Welche Anbieter es gibt, welche eingerichtet sind, und wie man sie baut."""

import os

from server.anbieter import elevenlabs
from server.anbieter.claude import ClaudeDenker
from server.anbieter.deepgram import DeepgramZuhoerer
from server.anbieter.form import AnbieterFehler, Denker, Sprecher, Zuhoerer
from server.anbieter.mitschreiber import DeepgramMitschreiber, schreibe_ganzes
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
                  schwelle_frueh: float | None = None, schluesselwoerter: list[str] | None = None) -> Zuhoerer:
    return DeepgramZuhoerer(voreilig, schwelle_ende, schwelle_frueh, schluesselwoerter)


def baue_mitschreiber(abtastrate: int = 16000) -> DeepgramMitschreiber:
    """Schreibt mit und unterscheidet die Stimmen. Für Meetings, nicht für das Gespräch mit Obtru."""
    return DeepgramMitschreiber(abtastrate)


def baue_denker(name: str) -> Denker:
    if name not in KOEPFE:
        raise AnbieterFehler(f"Unbekannter Gesprächskopf: {name}")
    schluessel, bauart = KOEPFE[name]
    if not _da(schluessel):
        raise AnbieterFehler(f"{schluessel} fehlt")
    return bauart()


_erste_stimme: str | None = None


async def erste_stimme() -> str:
    """Die erste Stimme im Konto. Wird nur einmal nachgeschlagen, das spart bei jedem Start Zeit."""
    global _erste_stimme
    if _erste_stimme is None:
        auswahl = await elevenlabs.stimmen()
        if not auswahl:
            raise AnbieterFehler("Im ElevenLabs-Konto ist keine Stimme vorhanden")
        _erste_stimme = auswahl[0]["id"]
    return _erste_stimme


async def baue_sprecher(stimme: str | None, modell: str | None, laufend: bool = True) -> Sprecher:
    stimme = stimme or os.environ.get("ELEVENLABS_STIMME", "").strip()
    if not stimme:
        stimme = await erste_stimme()
    bauart = elevenlabs.ElevenLabsSprecher if laufend else elevenlabs.ElevenLabsSatzSprecher
    return bauart(stimme, modell or elevenlabs.MODELLE[0])


async def sprich_und_hoere(text: str, stimme: str | None = None, modell: str | None = None) -> str:
    """Lässt die Stimme einen Text sprechen und schreibt die Aufnahme wieder mit, ohne Schlüsselwörter.

    So prüft Obtru, ob die Stimme ein Wort verständlich sagt: Hört ein neutraler Zuhörer das Gemeinte heraus?
    """
    stimme = stimme or os.environ.get("ELEVENLABS_STIMME", "").strip() or await erste_stimme()
    sprecher = elevenlabs.ElevenLabsSatzSprecher(stimme, modell or elevenlabs.MODELLE[0])
    ton = b"".join([stueck async for stueck in sprecher._satz(text)])
    if not ton:
        raise AnbieterFehler("Die Stimme hat nichts gesprochen")
    return " ".join(stueck.text for stueck in await schreibe_ganzes(ton, elevenlabs.ABTASTRATE)).strip()
