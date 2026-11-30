"""Gmail mit App-Passwort verbinden. Das Passwort liegt nur verschlüsselt bei den Verbindungen der Person.

Es wird nie protokolliert und nie angezeigt. Die Person kann es in ihrem
Google-Konto jederzeit löschen; dann meldet Obtru die Verbindung als gestört.
"""

import asyncio

from server.anbieter import tuer as anbieter
from server.anbindungen import verbindung

ADAPTER = "gmail"


async def verbinde(konto: dict, adresse: str, passwort: str) -> None:
    """Prüft die Anmeldung zum Lesen und Senden und speichert sie dann. Wirft AnbieterFehler mit verständlicher Meldung."""
    adresse = adresse.strip().lower()
    passwort = passwort.replace(" ", "")                    # Google zeigt das App-Passwort in Vierergruppen an
    if "@" not in adresse or len(passwort) < 8:
        raise ValueError("Bitte Gmail-Adresse und App-Passwort eintragen")
    await asyncio.to_thread(anbieter.gmail.pruefe, adresse, passwort)
    await asyncio.to_thread(verbindung.speichere, konto, ADAPTER, "", adresse, {"passwort": passwort})


def zugang(konto: dict) -> tuple[str, str] | None:
    """Adresse und App-Passwort, oder None, wenn Gmail nicht verbunden ist. Nur für Module, die lesen oder senden."""
    stand = verbindung.stand(konto).get(ADAPTER)
    marken = verbindung.marken(konto, ADAPTER) if stand else None
    return (stand["email"], marken["passwort"]) if stand and marken else None


def postfach_zugang(konto: dict) -> tuple[str, str] | None:
    """Wie zugang(), aber nur, wenn die Person erlaubt hat, dass Obtru ihr ganzes Postfach liest (Eingang und Gesendet)."""
    stand = verbindung.stand(konto).get(ADAPTER)
    return zugang(konto) if stand and stand["postfach"] else None


async def probe_mail(konto: dict) -> str:
    """Schickt eine kurze Probe an die eigene Adresse, damit die Person sieht, dass das Senden klappt."""
    gefunden = await asyncio.to_thread(zugang, konto)
    if gefunden is None:
        raise LookupError("Gmail ist nicht verbunden")
    adresse, passwort = gefunden
    nachricht = anbieter.gmail.baue_mail(adresse, [adresse], "Obtru: Probe",
                                         "Hallo,\n\ndiese Mail hat Obtru über dein Gmail gesendet. Das Senden klappt.\n\nObtru")
    try:
        await asyncio.to_thread(anbieter.gmail.sende, adresse, passwort, nachricht)
    except anbieter.AnbieterFehler as fehler:
        await asyncio.to_thread(verbindung.melde, konto, ADAPTER, str(fehler))
        raise
    await asyncio.to_thread(verbindung.melde, konto, ADAPTER, "", True)
    return adresse
