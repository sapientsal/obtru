"""Denken mit OpenAI, als zweiter Gesprächskopf zum Vergleich."""

import os
from collections.abc import AsyncIterator

import httpx2
import openai

from server.anbieter.form import AnbieterFehler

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


class OpenAIDenker:
    name = "openai"

    async def waerme(self) -> None:
        try:
            await kunde().models.retrieve(modell())
        except openai.APIError:
            pass

    async def antworte(self, anweisung: str, verlauf: list[dict]) -> AsyncIterator[str]:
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
                    yield ereignis.delta
        except openai.APIError as fehler:
            raise AnbieterFehler(f"OpenAI: {fehler}") from fehler
