"""Denken mit Claude. Für das Gespräch: schnelles Modell, ohne Nachdenk-Modus."""

from collections.abc import AsyncIterator

import anthropic
import httpx2

from server.anbieter.form import AnbieterFehler

MODELL = "claude-haiku-5-5"
MAX_AUSGABE = 600
_kunde: anthropic.AsyncAnthropic | None = None


def kunde() -> anthropic.AsyncAnthropic:
    """Eine dauerhafte Verbindung spart bei jeder Antwort den Verbindungsaufbau."""
    global _kunde
    if _kunde is None:
        # Üblich wäre: Verbindung nach 5 Sekunden Pause abbauen. Im Gespräch kostet der
        # Neuaufbau bei jeder Antwort Zeit, deshalb bleibt sie zwei Minuten offen.
        _kunde = anthropic.AsyncAnthropic(
            max_retries=1, timeout=30.0,
            http_client=anthropic.DefaultAsyncHttpxClient(limits=httpx2.Limits(
                max_connections=100, max_keepalive_connections=20, keepalive_expiry=120.0)),
        )
    return _kunde


class ClaudeDenker:
    name = "claude"

    def __init__(self, modell: str = MODELL):
        self.modell = modell

    async def waerme(self) -> None:
        try:
            await kunde().models.list(limit=1)
        except anthropic.APIError:
            pass

    async def antworte(self, anweisung: str, verlauf: list[dict]) -> AsyncIterator[str]:
        try:
            async with kunde().messages.stream(
                model=self.modell,
                max_tokens=MAX_AUSGABE,
                thinking={"type": "disabled"},
                output_config={"effort": "low"},
                # Die Anweisung bleibt gleich und wird beim Anbieter zwischengespeichert.
                system=[{"type": "text", "text": anweisung, "cache_control": {"type": "ephemeral"}}],
                messages=verlauf,
            ) as strom:
                async for stueck in strom.text_stream:
                    yield stueck
        except anthropic.APIError as fehler:
            raise AnbieterFehler(f"Claude: {fehler}") from fehler
