"""Wie es um die Anbieter steht: erreichbar, Schlüssel da, Guthaben leer? Für die Admin-Seite.

Am 02.12.2026 war das Guthaben beim KI-Modell aufgebraucht, und Obtru antwortete nicht mehr, ohne dass man sah, warum.
Hier fragt Obtru jeden Anbieter selbst:
- KI-Modell (Anthropic): Eine Abfrage des Guthabens gibt es dort für diesen Schlüssel nicht. Obtru stellt eine winzige
  Probe-Anfrage (ein Zeichen Antwort) und erkennt daran „Guthaben leer“, „Schlüssel ungültig“ oder „arbeitet“.
- Stimme (ElevenLabs): verbrauchte und verfügbare Zeichen des laufenden Zeitraums.
- Zuhören (Deepgram): das Guthaben des Projekts, sofern der Schlüssel das abfragen darf.
Schlüssel werden nie zurückgegeben. Das Ergebnis gilt eine Minute, damit die Seite die Anbieter nicht bestürmt.
"""

import asyncio
import os
import time
from datetime import UTC, datetime

import anthropic
import httpx

from server.anbieter.claude import MODELL, kunde

GILT_SEKUNDEN = 60.0
FRIST = httpx.Timeout(12.0, connect=5.0)
ZAHLEN = "Wo du auflädst: {wo}"
_gemerkt: dict = {"um": 0.0, "stand": []}


def _eintrag(anbieter: str, wofuer: str, lage: str, text: str, guthaben: str = "", wo: str = "") -> dict:
    """lage: ok, knapp, leer, fehlt (kein Schlüssel) oder fehler."""
    return {"anbieter": anbieter, "wofuer": wofuer, "lage": lage, "text": text, "guthaben": guthaben, "aufladen": wo}


def _da(name: str) -> str:
    return os.environ.get(name, "").strip()


def zahl(wert: float) -> str:
    """Eine Zahl mit Punkten als Tausendertrenner, wie man sie auf Deutsch schreibt."""
    return f"{int(wert):,}".replace(",", ".")


async def anthropic_stand() -> dict:
    wofuer, wo = "KI-Modell: Gespräch, Denken, Recherche", "console.anthropic.com, Billing"
    if not _da("ANTHROPIC_API_KEY"):
        return _eintrag("Anthropic", wofuer, "fehlt", "Der Schlüssel ANTHROPIC_API_KEY ist auf dem Server nicht gesetzt.", wo=wo)
    try:
        await kunde().with_options(timeout=15.0, max_retries=0).messages.create(model=MODELL, max_tokens=1, messages=[{"role": "user", "content": "."}])
    except anthropic.AuthenticationError:
        return _eintrag("Anthropic", wofuer, "fehler", "Der Schlüssel wird abgelehnt. Er ist falsch oder wurde gelöscht.", wo=wo)
    except anthropic.APIStatusError as fehler:
        meldung = str(getattr(fehler, "message", fehler)).lower()
        if "credit balance" in meldung or "billing" in meldung:
            return _eintrag("Anthropic", wofuer, "leer", "Das Guthaben ist aufgebraucht. Obtru kann gerade nicht denken und nicht antworten.", "leer", wo)
        if fehler.status_code == 429:
            return _eintrag("Anthropic", wofuer, "knapp", "Das Tempolimit ist gerade erreicht. Das Guthaben ist nicht leer.", wo=wo)
        return _eintrag("Anthropic", wofuer, "fehler", f"Der Anbieter meldet einen Fehler ({fehler.status_code}).", wo=wo)
    except anthropic.APIError:
        return _eintrag("Anthropic", wofuer, "fehler", "Der Anbieter ist gerade nicht erreichbar.", wo=wo)
    return _eintrag("Anthropic", wofuer, "ok", "Arbeitet. Wie viel Guthaben noch da ist, lässt sich von hier nicht abfragen; das steht nur in der Konsole.",
                    "nicht abfragbar", wo)


async def elevenlabs_stand(holen: httpx.AsyncClient) -> dict:
    wofuer, wo = "Stimme", "elevenlabs.io, Subscription"
    schluessel = _da("ELEVENLABS_API_KEY")
    if not schluessel:
        return _eintrag("ElevenLabs", wofuer, "fehlt", "Der Schlüssel ELEVENLABS_API_KEY ist auf dem Server nicht gesetzt.", wo=wo)
    try:
        antwort = await holen.get("https://api.elevenlabs.io/v1/user/subscription", headers={"xi-api-key": schluessel})
    except httpx.HTTPError:
        return _eintrag("ElevenLabs", wofuer, "fehler", "Der Anbieter ist gerade nicht erreichbar.", wo=wo)
    if antwort.status_code == 401:
        return _eintrag("ElevenLabs", wofuer, "fehler", "Der Schlüssel wird abgelehnt oder darf das Guthaben nicht abfragen.", wo=wo)
    if antwort.status_code != 200:
        return _eintrag("ElevenLabs", wofuer, "fehler", f"Der Anbieter meldet einen Fehler ({antwort.status_code}).", wo=wo)
    daten = antwort.json()
    verbraucht, grenze = int(daten.get("character_count") or 0), int(daten.get("character_limit") or 0)
    uebrig = max(grenze - verbraucht, 0)
    bis = daten.get("next_character_count_reset_unix")
    wann = f", neu ab {datetime.fromtimestamp(bis, UTC):%d.%m.%Y}" if bis else ""
    guthaben = f"noch {zahl(uebrig)} von {zahl(grenze)} Zeichen{wann}"
    if grenze and uebrig == 0:
        return _eintrag("ElevenLabs", wofuer, "leer", "Die Zeichen dieses Zeitraums sind aufgebraucht. Obtru kann gerade nicht sprechen.", guthaben, wo)
    knapp = bool(grenze) and uebrig < grenze * 0.1
    return _eintrag("ElevenLabs", wofuer, "knapp" if knapp else "ok", "Weniger als ein Zehntel der Zeichen ist übrig." if knapp else "Arbeitet.", guthaben, wo)


async def deepgram_stand(holen: httpx.AsyncClient) -> dict:
    wofuer, wo = "Zuhören und Mitschreiben", "console.deepgram.com, Billing"
    schluessel = _da("DEEPGRAM_API_KEY")
    if not schluessel:
        return _eintrag("Deepgram", wofuer, "fehlt", "Der Schlüssel DEEPGRAM_API_KEY ist auf dem Server nicht gesetzt.", wo=wo)
    kopf = {"Authorization": f"Token {schluessel}"}
    try:
        projekte = await holen.get("https://api.deepgram.com/v1/projects", headers=kopf)
        if projekte.status_code == 401:
            return _eintrag("Deepgram", wofuer, "fehler", "Der Schlüssel wird abgelehnt.", wo=wo)
        nummer = ((projekte.json().get("projects") or [{}])[0]).get("project_id") if projekte.status_code == 200 else None
        if not nummer:
            return _eintrag("Deepgram", wofuer, "ok", "Der Schlüssel gilt. Das Guthaben darf dieser Schlüssel nicht abfragen.", "nicht abfragbar", wo)
        guthaben = await holen.get(f"https://api.deepgram.com/v1/projects/{nummer}/balances", headers=kopf)
    except (httpx.HTTPError, ValueError):
        return _eintrag("Deepgram", wofuer, "fehler", "Der Anbieter ist gerade nicht erreichbar.", wo=wo)
    if guthaben.status_code != 200:
        return _eintrag("Deepgram", wofuer, "ok", "Der Schlüssel gilt. Das Guthaben darf dieser Schlüssel nicht abfragen.", "nicht abfragbar", wo)
    posten = guthaben.json().get("balances") or []
    summe = sum(float(p.get("amount") or 0) for p in posten)
    einheit = {"usd": "Dollar", "hour": "Stunden"}.get(str((posten[0] if posten else {}).get("units", "usd")).lower(), "Dollar")
    text = f"noch {summe:.2f}".replace(".", ",") + f" {einheit}"
    if posten and summe <= 0:
        return _eintrag("Deepgram", wofuer, "leer", "Das Guthaben ist aufgebraucht. Obtru kann gerade nicht zuhören.", text, wo)
    knapp = bool(posten) and einheit == "Dollar" and summe < 5
    return _eintrag("Deepgram", wofuer, "knapp" if knapp else "ok", "Weniger als fünf Dollar sind übrig." if knapp else "Arbeitet.", text, wo)


async def stand(frisch: bool = False) -> list[dict]:
    """Der Stand aller Anbieter, die Obtru zum Sprechen und Denken braucht. frisch: nicht den gemerkten Stand nehmen."""
    if not frisch and _gemerkt["stand"] and time.monotonic() - _gemerkt["um"] < GILT_SEKUNDEN:
        return _gemerkt["stand"]
    async with httpx.AsyncClient(timeout=FRIST) as holen:
        ergebnis = list(await asyncio.gather(anthropic_stand(), elevenlabs_stand(holen), deepgram_stand(holen)))
    geprueft = datetime.now(UTC).isoformat()
    _gemerkt.update(um=time.monotonic(), stand=[{**eintrag, "geprueft_am": geprueft} for eintrag in ergebnis])
    return _gemerkt["stand"]
