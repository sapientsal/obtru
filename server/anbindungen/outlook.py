"""Das eigene Outlook-Postfach verbinden: Anmeldung bei Microsoft, Rückweg, gültige Zugangsmarke.

Der Ablauf: Die Web-App fragt nach der Anmelde-Adresse. Die Person meldet
sich bei Microsoft an und erlaubt das Lesen. Microsoft schickt sie mit einem
einmaligen Code auf unseren Rückweg. Dort tauschen wir den Code gegen
Zugangsmarken und speichern sie verschlüsselt.
"""

import json
import os
import time
from uuid import UUID

from server.anbieter import tuer as anbieter
from server.anbindungen import ablage, verbindung
from server.kern.tuer import TresorFehler, oeffne, tresor_bereit, verschliesse

ADAPTER = "outlook"
ZUSTAND_GILT_SEKUNDEN = 900
ERNEUERN_VOR_ABLAUF_SEKUNDEN = 300


def server_adresse() -> str:
    return os.environ.get("SERVER_ADRESSE", "https://obtru-api.unfovia.com").rstrip("/")


def web_adresse() -> str:
    return os.environ.get("ERLAUBTE_HERKUNFT", "https://obtru.unfovia.com").split(",")[0].strip().rstrip("/")


def rueckweg() -> str:
    return f"{server_adresse()}/anbindungen/outlook/rueckweg"


def eingerichtet() -> bool:
    """Ob der Server alles hat, um Postfächer zu verbinden: App-Daten von Microsoft und den Tresor-Schlüssel."""
    return anbieter.microsoft.eingerichtet() and tresor_bereit()


def anmelde_adresse(konto: dict, weiteres: bool = False) -> str:
    """Die Adresse bei Microsoft. Der Zustand sagt uns auf dem Rückweg verschlüsselt, wer sich da verbindet, und ob es ein
    weiteres Postfach neben dem Hauptpostfach werden soll."""
    if not eingerichtet():
        raise anbieter.AnbieterFehler("Outlook ist auf diesem Server noch nicht eingerichtet")
    if not ablage.ist_an(konto["firma_id"], ADAPTER):
        raise anbieter.AnbieterFehler("Outlook ist für deine Firma nicht eingeschaltet")
    zustand = verschliesse(json.dumps({"konto": str(konto["id"]), "firma": str(konto["firma_id"]), "weiteres": weiteres}))
    return anbieter.microsoft.anmelde_adresse(rueckweg(), zustand)


def lies_zustand(zustand: str) -> dict:
    """Wer sich verbindet. Wirft einen Fehler, wenn der Zustand nicht von uns stammt oder zu alt ist."""
    try:
        daten = json.loads(oeffne(zustand, ZUSTAND_GILT_SEKUNDEN))
        return {"id": UUID(daten["konto"]), "firma_id": UUID(daten["firma"]), "weiteres": bool(daten.get("weiteres"))}
    except (TresorFehler, ValueError, KeyError) as fehler:
        raise anbieter.AnbieterFehler("Die Anmeldung ist abgelaufen oder ungültig. Bitte noch einmal verbinden.") from fehler


async def schliesse_ab(code: str, zustand: str) -> dict:
    """Der Rückweg von Microsoft: Code gegen Marken tauschen, Postfach merken. Gibt das Konto (id, firma_id) zurück."""
    konto = lies_zustand(zustand)
    weiteres = konto.pop("weiteres")
    marken = await anbieter.microsoft.tausche_code(code, rueckweg())
    profil = await anbieter.microsoft.profil(marken["zugang"])
    fach = verbindung.fach_fuer(konto, ADAPTER, profil["email"], weiteres)      # dieselbe Adresse noch einmal erneuert ihr Postfach
    verbindung.speichere(konto, ADAPTER, profil["name"], profil["email"], marken, fach)
    return konto


async def zugang(konto: dict, fach: str = "") -> str | None:
    """Eine gültige Zugangsmarke für das Postfach dieser Person, oder None, wenn nichts verbunden ist. fach: welches
    ihrer Outlook-Postfächer, leer ist das Hauptpostfach.

    Läuft die Marke bald ab, wird sie erneuert. Gelingt das nicht, wird der Fehler an der Verbindung vermerkt.
    """
    if not ablage.ist_an(konto["firma_id"], ADAPTER):
        return None
    marken = verbindung.marken(konto, ADAPTER, fach)
    if marken is None:
        return None
    if marken["laeuft_ab"] - time.time() > ERNEUERN_VOR_ABLAUF_SEKUNDEN:
        return marken["zugang"]
    try:
        marken = await anbieter.microsoft.erneuere(marken["erneuerung"])
    except anbieter.AnbieterFehler as fehler:
        verbindung.melde(konto, ADAPTER, f"Die Anmeldung bei Microsoft gilt nicht mehr. Bitte neu verbinden. ({fehler})", fach=fach)
        return None
    verbindung.setze_marken(konto, ADAPTER, marken, fach)
    return marken["zugang"]
