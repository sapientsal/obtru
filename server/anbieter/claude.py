"""Denken mit Claude. Für das Gespräch: schnelles Modell, ohne Nachdenk-Modus."""

from collections.abc import AsyncIterator

import anthropic

from server.anbieter.form import AnbieterFehler

MODELL = "claude-haiku-5-5"
MAX_AUSGABE = 600
_kunde: anthropic.AsyncAnthropic | None = None


def kunde() -> anthropic.AsyncAnthropic:
    """Eine dauerhafte Verbindung spart bei jeder Antwort den Verbindungsaufbau."""
    global _kunde
    if _kunde is None:
        _kunde = anthropic.AsyncAnthropic(max_retries=1, timeout=30.0)
    return _kunde


class ClaudeDenker:
    name = "claude"

    def __init__(self, modell: str = MODELL):
        self.modell = modell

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
