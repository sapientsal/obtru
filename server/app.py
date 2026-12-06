"""Einstieg des Servers. Hier werden nur die Module zusammengesteckt."""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from server.agenten import tuer as agenten
from server.anbindungen import tuer as anbindungen
from server.angebote import tuer as angebote
from server.aufgaben import tuer as aufgaben
from server.archiv import tuer as archiv
from server.auftraege import tuer as auftraege
from server.briefing import tuer as briefing
from server.erweiterung import tuer as erweiterung
from server.rueckmeldung import tuer as rueckmeldung
from server.freigaben import tuer as freigaben
from server.gedaechtnis import tuer as gedaechtnis
from server.hinweise import tuer as hinweise
from server.kern import tuer as kern
from server.kontakte import tuer as kontakte
from server.leads import tuer as leads
from server.anrufe import tuer as anrufe
from server.meetings import tuer as meetings
from server.mitteilungen import tuer as mitteilungen
from server.portale import tuer as portale
from server.post import tuer as post
from server.sprache import tuer as sprache
from server.termine import tuer as termine
from server.vertrieb import tuer as vertrieb
from server.werkzeuge import tuer as werkzeuge

AUFGEFALLEN_AB_STUNDE = 6      # deutsche Zeit
BRIEFING_AB_STUNDE = 6         # nach dem Mitdenken (gleiche Stunde, später angemeldet), vor dem ersten Blick aufs Handy
LEKTIONEN_AB_STUNDE = 3        # nachts: aus den Korrekturen des Vortags lernen, bevor das Briefing entsteht
HAENDLER_AB_STUNDE = 5         # die Händler einmal am Tag frisch aus dem CRM, vor dem Morgen
POST_ALLE_MINUTEN = 5            # im Gespräch holt Obtru zusätzlich sofort (sprache/frisch.py)
VERSION = "0.100.0"
PORTALE_ALLE_MINUTEN = 60          # so oft holt Obtru im Hintergrund Angebotslisten, Antworten und Aussprache
TEUER_ALLE_MINUTEN = 240           # Portale und Vertriebszahlen (Browser und KI) viermal am Tag; im Gespräch zusätzlich auf Zuruf
TEUER_BEIM_START_MINUTEN = 60      # und beim Start eines Gesprächs höchstens einmal je Stunde


def erlaubte_herkunft() -> list[str]:
    """Adressen der Web-App, die den Server ansprechen dürfen."""
    roh = os.environ.get("ERLAUBTE_HERKUNFT", "https://obtru.unfovia.com")
    return [teil.strip() for teil in roh.split(",") if teil.strip()]


@asynccontextmanager
async def lebenslauf(app: FastAPI):
    kern.starte()
    angebote.halte_alle_an()           # ein Neustart stoppt jeden Versand; nichts geht von selbst weiter raus
    leads.halte_alle_an()              # eine Recherche, die lief, steht danach als gestoppt da
    starte_werkzeuge()
    starte_plaene()
    starte_briefing()
    starte_karten()
    starte_hintergrund()
    yield
    auftraege.stoppe()
    kern.stoppe()


def starte_hintergrund() -> None:
    """Was regelmäßig von selbst geschieht. Hier wird verdrahtet, welches Modul welchen Lauf anmeldet."""
    auftraege.registriere_takt("post", POST_ALLE_MINUTEN, post.rufe_ab)
    auftraege.registriere_takt("geplante_mails", 1, post.sende_geplante)       # was die Person mit Zeitpunkt freigegeben hat
    auftraege.registriere_takt("google_kalender", POST_ALLE_MINUTEN, post.gleiche_google_ab)
    auftraege.registriere_takt("portale", TEUER_ALLE_MINUTEN, portale.hole_ab, TEUER_BEIM_START_MINUTEN)
    auftraege.registriere_takt("vertrieb", TEUER_ALLE_MINUTEN, vertrieb.erfasse, TEUER_BEIM_START_MINUTEN)
    auftraege.registriere_takt("angebote", PORTALE_ALLE_MINUTEN, angebote.hole_ab)
    auftraege.registriere_takt("antworten", PORTALE_ALLE_MINUTEN, angebote.hole_antworten)
    auftraege.registriere_takt("aussprache", PORTALE_ALLE_MINUTEN, sprache.lerne_aussprache)
    auftraege.registriere("aufgefallen", AUFGEFALLEN_AB_STUNDE, hinweise.erzeuge)
    auftraege.registriere("haendler", HAENDLER_AB_STUNDE, angebote.lies_haendler)
    auftraege.registriere("briefing", BRIEFING_AB_STUNDE, briefing.morgens)
    auftraege.registriere("lektionen", LEKTIONEN_AB_STUNDE, gedaechtnis.werte_korrekturen_aus)
    auftraege.registriere("aufraeumen", LEKTIONEN_AB_STUNDE, gedaechtnis.raeume_auf)      # nach den Lektionen, vor dem Briefing
    gedaechtnis.setze_gespraechsauftrag(sprache.baue_anweisung)       # der Prüfsatz fragt mit der Anweisung des echten Gesprächs
    auftraege.registriere("leads", HAENDLER_AB_STUNDE, leads.taeglich)       # aufräumen und an Fristen erinnern, vor dem Briefing
    anbindungen.bei_verbinden(post.starte_abruf)
    anbindungen.bei_verbinden(post.starte_google_abgleich)
    anbindungen.bei_trennen(post.bei_trennen)
    if kern.datenbank_vorhanden():
        auftraege.starte()


def starte_plaene() -> None:
    """Welche Schritte Pläne aus dem Gespräch verwenden dürfen. Jedes Modul bringt seine mit; Senden ist nicht dabei."""
    for art, beschreibung, angaben, ausfuehren in (*angebote.PLANSCHRITTE, *aufgaben.PLANSCHRITTE, *portale.PLANSCHRITTE):
        agenten.registriere_schritt(art, beschreibung, angaben, ausfuehren)


def starte_briefing() -> None:
    """Woraus das Briefing besteht. Jeder Bereich bringt seine Quelle mit; ein neuer Bereich meldet hier seine an.
    Rang: kleiner zuerst, was dein Ja braucht vor dem, was nur gut zu wissen ist."""
    for name, bereich, rang, lies, ziel in (
            ("aufgaben", "Aufgaben", 10, aufgaben.briefing, "aufgaben"), ("meetings", "Meetings", 15, meetings.briefing, "heute"),
            ("post", "Termine und Mails", 20, post.briefing, "heute"), ("leads", "Leads", 25, leads.briefing, "leads"),
            ("angebote", "Händler-Angebote", 30, angebote.briefing, "angebote"), ("gedaechtnis", "Gedächtnis", 38, gedaechtnis.briefing, "gedaechtnis"),
            ("hinweise", "Aufgefallen", 40, hinweise.briefing, "heute"), ("agenten", "Agenten", 50, agenten.briefing, "agenten")):
        briefing.registriere_quelle(name, bereich, rang, lies, ziel)


def starte_karten() -> None:
    """Was die Bereiche live zu einem Namen wissen. Ein neuer Bereich meldet hier seine Quelle an."""
    kontakte.registriere_quelle("Händler-Angebote", angebote.karten_saetze, angebote.karten_namen)
    kontakte.registriere_quelle("Leads", leads.karten_saetze, leads.karten_namen)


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
    app.include_router(anrufe.router)
    meetings.nach_dem_sortieren(anrufe.werte_aus)
    app.include_router(anbindungen.router)
    app.include_router(hinweise.router)
    app.include_router(post.router)
    app.include_router(portale.router)
    app.include_router(vertrieb.router)
    app.include_router(angebote.router)
    app.include_router(agenten.router)
    app.include_router(briefing.router)
    app.include_router(mitteilungen.router)
    app.include_router(termine.router)
    app.include_router(archiv.router)
    app.include_router(kontakte.router)
    app.include_router(leads.router)
    app.include_router(erweiterung.router)
    app.include_router(rueckmeldung.router)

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
