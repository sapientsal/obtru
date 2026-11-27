"""Einloggen in ein Portal. Das Passwort wird nur eingetippt, nie gespeichert und nie protokolliert.

Gespeichert wird danach nur die Anmeldung des Browsers (wie „angemeldet
bleiben“). Mit ihr kommt Obtru wieder hinein, bis das Portal sie beendet.
"""

from server.portale import browser
from server.portale.browser import PortalFehler

PASSWORT = "input[type=password]:visible"
BENUTZER = ("input[autocomplete=username]:visible", "input[type=email]:visible", "input[name*=mail i]:visible",
            "input[name*=user i]:visible", "input[name*=login i]:visible", "input[id*=mail i]:visible",
            "input[type=text]:visible")
CODE = "input[autocomplete=one-time-code]:visible, input[name*=otp i]:visible, input[name*=code i]:visible"


async def _erstes(seite, auswahlen: tuple[str, ...]):
    for auswahl in auswahlen:
        feld = seite.locator(auswahl).first
        if await feld.count():
            return feld
    return None


async def _abschicken(seite, feld) -> None:
    await feld.press("Enter")
    try:
        await seite.wait_for_load_state("domcontentloaded", timeout=10_000)
    except Exception:
        pass
    await browser.warte_auf_ruhe(seite)


async def melde_an(anmelde_adresse: str, benutzer: str, passwort: str) -> dict:
    """Loggt sich ein und gibt die Anmeldung des Browsers zurück. Wirft PortalFehler mit verständlicher Meldung."""
    async with browser.oeffne(anmelde_adresse) as kontext:
        seite = await kontext.new_page()
        await browser.gehe_zu(seite, anmelde_adresse)
        feld_passwort = seite.locator(PASSWORT).first
        if not await feld_passwort.count():                      # zweistufig: erst die Adresse, dann das Passwort
            feld_benutzer = await _erstes(seite, BENUTZER)
            if feld_benutzer is None:
                raise PortalFehler("Auf dieser Seite finde ich kein Anmeldefeld. Stimmt die Adresse der Login-Seite?")
            await feld_benutzer.fill(benutzer)
            await _abschicken(seite, feld_benutzer)
            feld_passwort = seite.locator(PASSWORT).first
            if not await feld_passwort.count():
                raise PortalFehler("Nach der E-Mail-Adresse kam kein Feld für das Passwort. Meldest du dich dort vielleicht mit Google an?")
        else:
            feld_benutzer = await _erstes(seite, BENUTZER)
            if feld_benutzer is None:
                raise PortalFehler("Auf dieser Seite finde ich kein Feld für die E-Mail-Adresse")
            await feld_benutzer.fill(benutzer)
        await feld_passwort.fill(passwort)
        await _abschicken(seite, feld_passwort)
        if await seite.locator(CODE).count():
            raise PortalFehler("Das Portal fragt nach einem Code. Das kann Obtru noch nicht, das kommt als Nächstes.")
        if await seite.locator(PASSWORT).count():
            raise PortalFehler("Die Anmeldung hat nicht geklappt. Stimmen E-Mail und Passwort?")
        return {"zustand": await kontext.storage_state(), "nach_dem_login": seite.url}


async def noch_angemeldet(seite) -> bool:
    """Steht auf der Seite ein Passwortfeld, hat das Portal die Anmeldung beendet."""
    return not await seite.locator(PASSWORT).count()
