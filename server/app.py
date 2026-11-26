"""Einstieg des Servers. Hier werden nur die Module zusammengesteckt."""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from server.anbindungen import tuer as anbindungen
from server.aufgaben import tuer as aufgaben
from server.freigaben import tuer as freigaben
from server.gedaechtnis import tuer as gedaechtnis
from server.kern import tuer as kern
from server.meetings import tuer as meetings
from server.sprache import tuer as sprache
from server.werkzeuge import tuer as werkzeuge

VERSION = "0.15.0"


def erlaubte_herkunft() -> list[str]:
    """Adressen der Web-App, die den Server ansprechen dürfen."""
    roh = os.environ.get("ERLAUBTE_HERKUNFT", "https://obtru.unfovia.com")
    return [teil.strip() for teil in roh.split(",") if teil.strip()]


@asynccontextmanager
async def lebenslauf(app: FastAPI):
    kern.starte()
    starte_werkzeuge()
    yield
    kern.stoppe()


def starte_werkzeuge() -> None:
    """Werkzeuge finden und mit den Freigaben verbinden. Die Vorlage nur in der Test-Umgebung."""
    werkzeuge.lade_alle(mit_vorlage=kern.demo_anmeldung())
    freigaben.setze_ausfuehrer(werkzeuge.fuehre_freigegebenes_aus)


def erstelle_app() -> FastAPI:
    app = FastAPI(title="Obtru Server", version=VERSION, lifespan=lebenslauf)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=erlaubte_herkunft(),
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(kern.router)
    app.include_router(freigaben.router)
    app.include_router(werkzeuge.router)
    app.include_router(sprache.router)
    app.include_router(gedaechtnis.router)
    app.include_router(aufgaben.router)
    app.include_router(meetings.router)
    app.include_router(anbindungen.router)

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
