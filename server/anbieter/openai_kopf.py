"""Denken mit OpenAI, als zweiter Gesprächskopf zum Vergleich."""

import os
from collections.abc import AsyncIterator

import httpx2
import openai

from server.anbieter.form import AnbieterFehler, schaetze_token

STANDARD_MODELL = "gpt-6-luna"
MAX_AUSGABE = 600
_kunde: openai.AsyncOpenAI | None = None


def kunde() -> openai.AsyncOpenAI:
    global _kunde
    if _kunde is None:
        _kunde = openai.AsyncOpenAI(
            max_retries=1, timeout=30.0,
            http_client=openai.DefaultAsyncHttpxClient(limits=httpx2.Limits(
                max_connections=100, max_keepalive_connections=20, keepalive_expiry=120.0)),
        )
    return _kunde


def modell() -> str:
    return os.environ.get("OPENAI_MODELL", "").strip() or STANDARD_MODELL


def merke_verbrauch(verbrauch, zaehler: dict) -> None:
    """Übernimmt die echten Zahlen des Anbieters."""
    if verbrauch is None:
        return
    gelesen = getattr(getattr(verbrauch, "input_tokens_details", None), "cached_tokens", 0) or 0
    zaehler.update(geschaetzt=False, eingabe=max((verbrauch.input_tokens or 0) - gelesen, 0),
                   ausgabe=verbrauch.output_tokens or 0, cache_gelesen=gelesen)


class OpenAIDenker:
    name = "openai"

    @property
    def modell(self) -> str:
        return modell()

    async def waerme(self) -> None:
        try:
            await kunde().models.retrieve(modell())
        except openai.APIError:
            pass

    async def antworte(self, anweisung: str, verlauf: list[dict], zaehler: dict | None = None) -> AsyncIterator[str]:
        zaehler = {} if zaehler is None else zaehler
        zaehler.update(modell=modell(), geschaetzt=True, ausgabe=0,
                       eingabe=schaetze_token(anweisung + str(verlauf)))
        try:
            strom = await kunde().responses.create(
                model=modell(),
                instructions=anweisung,
                input=verlauf,
                reasoning={"effort": "none"},
                max_output_tokens=MAX_AUSGABE,
                stream=True,
            )
            async for ereignis in strom:
                if ereignis.type == "response.output_text.delta":
                    zaehler["ausgabe"] += schaetze_token(ereignis.delta)
                    yield ereignis.delta
                elif ereignis.type == "response.completed":
                    merke_verbrauch(ereignis.response.usage, zaehler)
        except openai.APIError as fehler:
            raise AnbieterFehler(f"OpenAI: {fehler}") from fehler
