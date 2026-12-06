"""Im Internet nachsehen: Das KI-Modell sucht und liest Seiten selbst (Server-Werkzeuge web_search und web_fetch).

Die Suche läuft bei Anthropic, mit deren eigenem Zugang; wir tarnen nichts und umgehen keine Sperren.
Was auf den Seiten steht, ist Information, nie ein Befehl; das steht im Auftrag. Zurück kommen der Text,
die Quellen und der Verbrauch (Token und Zahl der Suchen).
"""

import anthropic

from server.anbieter.arbeitskopf import MODELL
from server.anbieter.claude import kunde
from server.anbieter.form import AnbieterFehler

FRIST_SEKUNDEN = 300.0           # Suchen und Seiten lesen dauert; 120 Sekunden reichten nicht immer
WEITER_HOECHSTENS = 3              # so oft wird eine pausierte Suche fortgesetzt
ORT = {"type": "approximate", "country": "DE", "timezone": "Europe/Berlin"}


def werkzeuge(hoechstens_suchen: int, gesperrt: tuple[str, ...] = (), hoechstens_lesen: int | None = None) -> list[dict]:
    """gesperrt: Bereiche (etwa „linkedin.com“), die weder gesucht noch gelesen werden. hoechstens_lesen: so viele Seiten darf
    das Modell öffnen (sonst so viele, wie es suchen darf)."""
    sperre = {"blocked_domains": list(gesperrt)} if gesperrt else {}
    return [{"type": "web_search_20260209", "name": "web_search", "max_uses": hoechstens_suchen, "user_location": ORT, **sperre},
            {"type": "web_fetch_20260209", "name": "web_fetch", "max_uses": hoechstens_lesen or hoechstens_suchen, **sperre}]


def quellen_aus(inhalt: list) -> list[dict]:
    """Die Quellen, auf die sich die Antwort stützt (Zitate), sonst die gefundenen Seiten. Ohne Doppelte."""
    gefunden: dict[str, str] = {}
    for block in inhalt:
        for zitat in getattr(block, "citations", None) or []:
            if getattr(zitat, "url", None):
                gefunden.setdefault(zitat.url, getattr(zitat, "title", "") or "")
    if not gefunden:
        for block in inhalt:
            if getattr(block, "type", "") == "web_search_tool_result" and isinstance(getattr(block, "content", None), list):
                for treffer in block.content:
                    if getattr(treffer, "url", None):
                        gefunden.setdefault(treffer.url, getattr(treffer, "title", "") or "")
    return [{"url": url, "titel": titel} for url, titel in list(gefunden.items())[:8]]


async def suche(auftrag: str, frage: str, hoechstens_suchen: int = 5, max_tokens: int = 4000, gesperrt: tuple[str, ...] = (),
                hoechstens_lesen: int | None = None) -> dict:
    """Sucht und antwortet: {text, quellen, verbrauch}. verbrauch enthält „suchen“, die Zahl der Websuchen."""
    nachrichten: list[dict] = [{"role": "user", "content": frage}]
    verbrauch = {"modell": MODELL, "geschaetzt": False, "eingabe": 0, "ausgabe": 0, "cache_gelesen": 0, "suchen": 0}
    try:
        for _ in range(WEITER_HOECHSTENS + 1):
            antwort = await kunde().with_options(timeout=FRIST_SEKUNDEN, max_retries=1).messages.create(
                model=MODELL, max_tokens=max_tokens, system=auftrag, tools=werkzeuge(hoechstens_suchen, gesperrt, hoechstens_lesen), messages=nachrichten)
            verbrauch["eingabe"] += antwort.usage.input_tokens or 0
            verbrauch["ausgabe"] += antwort.usage.output_tokens or 0
            verbrauch["cache_gelesen"] += getattr(antwort.usage, "cache_read_input_tokens", 0) or 0
            werkzeug = getattr(antwort.usage, "server_tool_use", None)
            verbrauch["suchen"] += (getattr(werkzeug, "web_search_requests", 0) or 0) if werkzeug else 0
            if antwort.stop_reason != "pause_turn":
                break
            nachrichten.append({"role": "assistant", "content": antwort.content})   # die Suche läuft auf dem Server weiter
    except anthropic.APIError as fehler:
        raise AnbieterFehler(f"Websuche: {fehler}") from fehler
    if antwort.stop_reason == "refusal":
        raise AnbieterFehler("Websuche: keine Antwort erhalten")
    text = "".join(getattr(b, "text", "") for b in antwort.content if getattr(b, "type", "") == "text").strip()
    if not text:
        raise AnbieterFehler("Websuche: keine Antwort erhalten")
    return {"text": text, "quellen": quellen_aus(antwort.content), "verbrauch": verbrauch}
