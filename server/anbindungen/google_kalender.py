"""Den eigenen Google Kalender verbinden: Anmeldung bei Google, Rückweg, gültige Zugangsmarke. Gebaut wie outlook.py.

Der Ablauf: Die Web-App fragt nach der Anmelde-Adresse. Die Person meldet
sich bei Google an und erlaubt den Zugriff auf Termine. Google schickt sie mit einem
einmaligen Code auf unseren Rückweg. Dort tauschen wir den Code gegen
Zugangsmarken und speichern sie verschlüsselt.
"""

import json
import time
from uuid import UUID

from server.anbieter import tuer as anbieter
from server.anbindungen import ablage, verbindung
from server.anbindungen.outlook import server_adresse, web_adresse
from server.kern.tuer import TresorFehler, oeffne, tresor_bereit, verschliesse

ADAPTER = "google_kalender"
ZUSTAND_GILT_SEKUNDEN = 900
ERNEUERN_VOR_ABLAUF_SEKUNDEN = 300


def rueckweg() -> str:
    return f"{server_adresse()}/anbindungen/google_kalender/rueckweg"


def eingerichtet() -> bool:
    """Ob der Server alles hat, um Google Kalender zu verbinden: App-Daten von Google und den Tresor-Schlüssel."""
    return anbieter.google_kalender.eingerichtet() and tresor_bereit()


def anmelde_adresse(konto: dict) -> str:
    """Die Adresse bei Google. Der Zustand sagt uns auf dem Rückweg verschlüsselt, wer sich da verbindet."""
    if not eingerichtet():
        raise anbieter.AnbieterFehler("Google Kalender ist auf diesem Server noch nicht eingerichtet")
    if not ablage.ist_an(konto["firma_id"], ADAPTER):
        raise anbieter.AnbieterFehler("Google Kalender ist für deine Firma nicht eingeschaltet")
    zustand = verschliesse(json.dumps({"konto": str(konto["id"]), "firma": str(konto["firma_id"])}))
    return anbieter.google_kalender.anmelde_adresse(rueckweg(), zustand)


def lies_zustand(zustand: str) -> dict:
    """Wer sich verbindet. Wirft einen Fehler, wenn der Zustand nicht von uns stammt oder zu alt ist."""
    try:
        daten = json.loads(oeffne(zustand, ZUSTAND_GILT_SEKUNDEN))
        return {"id": UUID(daten["konto"]), "firma_id": UUID(daten["firma"])}
    except (TresorFehler, ValueError, KeyError) as fehler:
        raise anbieter.AnbieterFehler("Die Anmeldung ist abgelaufen oder ungültig. Bitte noch einmal verbinden.") from fehler


async def schliesse_ab(code: str, zustand: str) -> dict:
    """Der Rückweg von Google: Code gegen Marken tauschen, Kalender merken. Gibt das Konto (id, firma_id) zurück."""
    konto = lies_zustand(zustand)
    marken = await anbieter.google_kalender.tausche_code(code, rueckweg())
    profil = await anbieter.google_kalender.profil(marken["zugang"])
    verbindung.speichere(konto, ADAPTER, profil["name"], profil["email"], marken)
    return konto


async def zugang(konto: dict) -> str | None:
    """Eine gültige Zugangsmarke für den Google Kalender dieser Person, oder None, wenn nichts verbunden ist.

    Läuft die Marke bald ab, wird sie erneuert. Gelingt das nicht, wird der Fehler an der Verbindung vermerkt.
    """
    if not ablage.ist_an(konto["firma_id"], ADAPTER):
        return None
    marken = verbindung.marken(konto, ADAPTER)
    if marken is None:
        return None
    if marken["laeuft_ab"] - time.time() > ERNEUERN_VOR_ABLAUF_SEKUNDEN:
        return marken["zugang"]
    try:
        marken = await anbieter.google_kalender.erneuere(marken["erneuerung"])
    except anbieter.AnbieterFehler as fehler:
        verbindung.melde(konto, ADAPTER, f"Die Anmeldung bei Google gilt nicht mehr. Bitte neu verbinden. ({fehler})")
        return None
    verbindung.setze_marken(konto, ADAPTER, marken)
    return marken["zugang"]
