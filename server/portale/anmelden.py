"""Einloggen in ein Portal. Das Passwort wird nur eingetippt, nie gespeichert und nie protokolliert.

Gespeichert wird danach nur die Anmeldung des Browsers (wie „angemeldet
bleiben“) und über welche Bereiche der Login lief. Mit beidem kommt Obtru
wieder hinein, bis das Portal die Anmeldung beendet.
"""

import asyncio
import re

from server.portale import browser, live as live_ansicht
from server.portale.browser import PortalFehler

PASSWORT = "input[type=password]:visible"
BENUTZER = ("input[autocomplete=username]:visible", "input[type=email]:visible", "input[name*=mail i]:visible",
            "input[name*=user i]:visible", "input[name*=login i]:visible", "input[id*=mail i]:visible",
            "input[type=text]:visible")
CODE = "input[autocomplete=one-time-code]:visible, input[name*=otp i]:visible, input[name*=code i]:visible"
KNOPF = re.compile(r"^\s*(anmelden|einloggen|login|log in|sign in|weiter|fortfahren|continue|next)\s*$", re.IGNORECASE)
MELDUNG = "[role=alert]:visible, [aria-live]:visible, [class*=error i]:visible, [class*=fehler i]:visible, [class*=invalid i]:visible"
WARTEN_SEKUNDEN = 15


async def _erstes(seite, auswahlen: tuple[str, ...]):
    for auswahl in auswahlen:
        feld = seite.locator(auswahl).first
        if await feld.count():
            return feld
    return None


async def _knopf(seite):
    """Der Knopf, der das Formular abschickt: ein Absende-Knopf oder einer mit „Anmelden“, „Weiter“ …"""
    for kandidat in (seite.locator("button[type=submit]:visible, input[type=submit]:visible").first,
                     seite.get_by_role("button", name=KNOPF).first):
        if await kandidat.count():
            return kandidat
    return None


async def _abschicken(seite, feld) -> None:
    """Klickt den Absende-Knopf, sonst Enter. Wartet dann, bis die Seite weiter ist oder einen Fehler zeigt."""
    vorher = seite.url
    knopf = await _knopf(seite)
    try:
        if knopf is not None:
            await knopf.click(timeout=5000)
        else:
            await feld.press("Enter")
    except Exception:
        await feld.press("Enter")
    for _ in range(WARTEN_SEKUNDEN * 2):
        await asyncio.sleep(0.5)
        if seite.url != vorher or not await seite.locator(PASSWORT).count() or await _meldung(seite):
            break
    await browser.warte_auf_ruhe(seite)


async def _meldung(seite) -> str:
    """Was die Seite selbst als Fehler anzeigt, zum Beispiel „Falsches Passwort“."""
    try:
        texte = [" ".join((await element.inner_text()).split()) for element in await seite.locator(MELDUNG).all()]
    except Exception:
        return ""
    return " · ".join(dict.fromkeys(text for text in texte if 3 <= len(text) <= 200))[:300]


async def _fehler(seite, meldung: str) -> PortalFehler:
    anzeige = await _meldung(seite)
    return PortalFehler(f"{meldung} Die Seite zeigt: „{anzeige}“" if anzeige else meldung, await browser.bildschirmfoto(seite))


async def melde_an(anmelde_adresse: str, benutzer: str, passwort: str, live: live_ansicht.Live | None = None) -> dict:
    """Loggt sich ein. Gibt die Anmeldung des Browsers, die Seite danach und die Bereiche des Logins zurück.

    Mit live: Zeigt die Seite eine Mensch-Prüfung oder bleibt der Login hängen, darf die Person selbst tippen.
    """
    async with browser.oeffne(anmelde_adresse, beim_login=True) as kontext:
        seite = await kontext.new_page()
        await browser.gehe_zu(seite, anmelde_adresse)
        feld_passwort = seite.locator(PASSWORT).first
        if not await feld_passwort.count():                      # zweistufig: erst die Adresse, dann das Passwort
            feld_benutzer = await _erstes(seite, BENUTZER)
            if feld_benutzer is None:
                raise await _fehler(seite, "Auf dieser Seite finde ich kein Anmeldefeld. Stimmt die Adresse der Login-Seite?")
            await feld_benutzer.fill(benutzer)
            await _abschicken(seite, feld_benutzer)
            feld_passwort = seite.locator(PASSWORT).first
            if not await feld_passwort.count():
                raise await _fehler(seite, "Nach der E-Mail-Adresse kam kein Feld für das Passwort. Meldest du dich dort vielleicht mit Google an?")
        else:
            feld_benutzer = await _erstes(seite, BENUTZER)
            if feld_benutzer is None:
                raise await _fehler(seite, "Auf dieser Seite finde ich kein Feld für die E-Mail-Adresse.")
            await feld_benutzer.fill(benutzer)
        await feld_passwort.fill(passwort)
        if live is None or not await live_ansicht.pruefung_da(seite):
            await _abschicken(seite, feld_passwort)
        haengt = await seite.locator(PASSWORT).count() and not await seite.locator(CODE).count()
        if live is not None and haengt and (await live_ansicht.pruefung_da(seite) or not await _meldung(seite)):
            async def ist_drin() -> bool:
                return not await seite.locator(PASSWORT).count()

            async def schicke_ab() -> None:
                feld = seite.locator(PASSWORT).first
                if not await feld.input_value():          # die Seite hat das Feld geleert: noch einmal eintragen
                    await feld.fill(passwort)
                await _abschicken(seite, feld)

            await live_ansicht.begleite(seite, live, ist_drin, schicke_ab)
        if await seite.locator(CODE).count() and live is not None:
            await _code_abfragen(seite, live)
        if await seite.locator(CODE).count():
            raise await _fehler(seite, "Das Portal fragt nach einem Bestätigungscode. Den gibst du in der Live-Ansicht ein.")
        if await seite.locator(PASSWORT).count():
            raise await _fehler(seite, "Die Anmeldung hat nicht geklappt.")
        return {"zustand": await kontext.storage_state(), "nach_dem_login": seite.url, "bereiche": sorted(kontext.bereiche)}


async def _code_abfragen(seite, live: live_ansicht.Live) -> None:
    """Das Portal will einen Bestätigungscode (per Mail, SMS oder App). Den tippt die Person selbst ein."""
    await seite.locator(CODE).first.focus()                 # damit das Eingetippte im Code-Feld landet

    async def ist_drin() -> bool:
        return not await seite.locator(CODE).count() and not await seite.locator(PASSWORT).count()

    async def schicke_ab() -> None:
        await _abschicken(seite, seite.locator(CODE).first)

    await live_ansicht.begleite(seite, live, ist_drin, schicke_ab,
                                meldung="Das Portal fragt nach einem Bestätigungscode. Gib ihn unten ein und tippe auf „Weiter“.")


async def noch_angemeldet(seite) -> bool:
    """Steht auf der Seite ein Passwortfeld, hat das Portal die Anmeldung beendet."""
    return not await seite.locator(PASSWORT).count()
