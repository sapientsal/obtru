"""Gmail mit App-Passwort verbinden. Das Passwort liegt nur verschlüsselt bei den Verbindungen der Person.

Es wird nie protokolliert und nie angezeigt. Die Person kann es in ihrem
Google-Konto jederzeit löschen; dann meldet Obtru die Verbindung als gestört.
"""

import asyncio

from server.anbieter import tuer as anbieter
from server.anbindungen import verbindung

ADAPTER = "gmail"


async def verbinde(konto: dict, adresse: str, passwort: str, weiteres: bool = False, bezeichnung: str = "") -> str:
    """Prüft die Anmeldung zum Lesen und Senden und speichert sie dann. Wirft AnbieterFehler mit verständlicher Meldung.
    weiteres: als weiteres Postfach neben dem Haupt-Gmail; das liest Obtru dann gleich als Postfach. Gibt das Fach zurück."""
    adresse = adresse.strip().lower()
    passwort = passwort.replace(" ", "")                    # Google zeigt das App-Passwort in Vierergruppen an
    if "@" not in adresse or len(passwort) < 8:
        raise ValueError("Bitte Gmail-Adresse und App-Passwort eintragen")
    await asyncio.to_thread(anbieter.gmail.pruefe, adresse, passwort)
    fach = await asyncio.to_thread(verbindung.fach_fuer, konto, ADAPTER, adresse, weiteres)
    await asyncio.to_thread(verbindung.speichere, konto, ADAPTER, "", adresse, {"passwort": passwort}, fach, bezeichnung)
    if fach:
        await asyncio.to_thread(verbindung.setze_postfach, konto, ADAPTER, True, fach)
    return fach


def _eintrag(konto: dict, fach: str) -> dict | None:
    return next((eins for eins in verbindung.postfaecher(konto) if eins["adapter"] == ADAPTER and eins["fach"] == fach), None)


def zugang(konto: dict, fach: str = "") -> tuple[str, str] | None:
    """Adresse und App-Passwort, oder None, wenn Gmail nicht verbunden ist. Nur für Module, die lesen oder senden.
    fach: welches der Gmail-Postfächer, leer ist das Haupt-Gmail."""
    stand = _eintrag(konto, fach)
    marken = verbindung.marken(konto, ADAPTER, fach) if stand else None
    return (stand["email"], marken["passwort"]) if stand and marken else None


def postfach_zugang(konto: dict, fach: str = "") -> tuple[str, str] | None:
    """Wie zugang(), aber nur, wenn die Person erlaubt hat, dass Obtru ihr ganzes Postfach liest (Eingang und Gesendet)."""
    stand = _eintrag(konto, fach)
    return zugang(konto, fach) if stand and stand["postfach"] else None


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
