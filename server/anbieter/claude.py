"""Denken mit Claude. Für das Gespräch: schnelles Modell, ohne Nachdenk-Modus."""

from collections.abc import AsyncIterator

import anthropic
import httpx2

from server.anbieter.form import AnbieterFehler, schaetze_token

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


def merke_verbrauch(strom, zaehler: dict) -> None:
    """Übernimmt die echten Zahlen des Anbieters, auch wenn die Antwort abgebrochen wurde."""
    try:
        verbrauch = strom.current_message_snapshot.usage
    except Exception:
        return  # noch keine Zahlen da: Es bleibt bei der Schätzung.
    zaehler.update(
        geschaetzt=False,
        eingabe=verbrauch.input_tokens or 0,
        ausgabe=max(verbrauch.output_tokens or 0, 0),
        cache_gelesen=getattr(verbrauch, "cache_read_input_tokens", 0) or 0,
        cache_geschrieben=getattr(verbrauch, "cache_creation_input_tokens", 0) or 0,
    )


TRENNER = "— Ab hier steht, was sich im Lauf des Tages ändert. —"


def bloecke(anweisung: str) -> list[dict]:
    """Die Anweisung in Teilen, die der Anbieter einzeln zwischenspeichert: erst der feste Teil, dann der wechselnde.
    Ändert sich nur das Wissen, wird der feste Teil nicht neu gelesen; das spart bei jeder Antwort Zeit."""
    fest, trenner, wechselnd = anweisung.partition(TRENNER)
    teile = [fest.rstrip(), f"{TRENNER}{wechselnd}"] if trenner and fest.strip() and wechselnd.strip() else [anweisung]
    return [{"type": "text", "text": teil, "cache_control": {"type": "ephemeral"}} for teil in teile]


class ClaudeDenker:
    name = "claude"

    def __init__(self, modell: str = MODELL):
        self.modell = modell

    async def waerme(self) -> None:
        try:
            await kunde().models.list(limit=1)
        except anthropic.APIError:
            pass

    async def antworte(self, anweisung: str, verlauf: list[dict], zaehler: dict | None = None) -> AsyncIterator[str]:
        zaehler = {} if zaehler is None else zaehler
        zaehler.update(modell=self.modell, geschaetzt=True, ausgabe=0,
                       eingabe=schaetze_token(anweisung + str(verlauf)))
        strom = None
        try:
            async with kunde().messages.stream(
                model=self.modell,
                max_tokens=MAX_AUSGABE,
                thinking={"type": "disabled"},
                output_config={"effort": "low"},
                # Die Anweisung bleibt gleich und wird beim Anbieter zwischengespeichert.
                system=bloecke(anweisung),
                messages=verlauf,
            ) as strom:
                async for stueck in strom.text_stream:
                    zaehler["ausgabe"] += schaetze_token(stueck)
                    yield stueck
        except anthropic.APIError as fehler:
            raise AnbieterFehler(f"Claude: {fehler}") from fehler
        finally:
            merke_verbrauch(strom, zaehler)
