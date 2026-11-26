"""Einstieg des Servers. Hier werden nur die Module zusammengesteckt."""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from server.kern import tuer as kern

VERSION = "0.2.0"


def erlaubte_herkunft() -> list[str]:
    """Adressen der Web-App, die den Server ansprechen dürfen."""
    roh = os.environ.get("ERLAUBTE_HERKUNFT", "https://obtru.unfovia.com")
    return [teil.strip() for teil in roh.split(",") if teil.strip()]


@asynccontextmanager
async def lebenslauf(app: FastAPI):
    kern.starte()
    yield
    kern.stoppe()


def erstelle_app() -> FastAPI:
    app = FastAPI(title="Obtru Server", version=VERSION, lifespan=lebenslauf)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=erlaubte_herkunft(),
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(kern.router)

    @app.get("/gesund")
    def gesund() -> dict[str, str]:
        """Lebenszeichen. Coolify und die Web-App fragen hier nach."""
        return {
            "status": "ok",
            "dienst": "obtru-server",
            "version": VERSION,
            "datenbank": "verbunden" if kern.datenbank_vorhanden() else "fehlt",
        }

    return app


app = erstelle_app()
