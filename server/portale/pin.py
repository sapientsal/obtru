"""Einloggen über einen Namen in einer Liste und eine PIN, wie bei den Test-Zugängen im eigenen CRM.

Obtru sucht den Namen auf der Login-Seite, tippt ihn an und gibt die PIN
ein: in ein Feld, in einzelne Ziffernfelder oder über Ziffernknöpfe.
Findet er etwas nicht, übernimmt die Person in der Live-Ansicht. Die PIN
wird wie ein Passwort behandelt: nie gespeichert, nie protokolliert.
"""

import asyncio
from urllib.parse import urlsplit

from server.portale import browser, live as live_ansicht
from server.portale.browser import PortalFehler

PIN_FELD = ("input[type=password]:visible, input[inputmode=numeric]:visible, input[name*=pin i]:visible, "
            "input[id*=pin i]:visible, input[type=tel]:visible, input[type=number]:visible")
WARTEN_SEKUNDEN = 15


def auf_login_seite(seite, anmelde_adresse: str) -> bool:
    """Steht der Browser noch (oder wieder) auf der Login-Seite?"""
    return urlsplit(seite.url).path.rstrip("/") == urlsplit(anmelde_adresse).path.rstrip("/")


def auf_login_seite_ist_start(start: str, anmelde_adresse: str) -> bool:
    """Liegen Login und Startseite unter derselben Adresse, taugt die Adresse nicht als Zeichen für „abgemeldet“."""
    return urlsplit(start).path.rstrip("/") == urlsplit(anmelde_adresse).path.rstrip("/")


async def _waehle_namen(seite, name: str) -> bool:
    for kandidat in (seite.get_by_role("button", name=name, exact=True), seite.get_by_text(name, exact=True)):
        if await kandidat.count():
            ziel = kandidat.first
            await ziel.scroll_into_view_if_needed()
            await ziel.click()
            await asyncio.sleep(0.8)
            return True
    return False


async def _gib_pin_ein(seite, pin: str) -> bool:
    felder = seite.locator(PIN_FELD)
    anzahl = await felder.count()
    if anzahl >= 2 and anzahl == len(pin):                 # je Ziffer ein eigenes Feld
        for nr, ziffer in enumerate(pin):
            await felder.nth(nr).fill(ziffer)
        return True
    if anzahl:
        await felder.first.fill(pin)
        await felder.first.press("Enter")
        return True
    for ziffer in pin:                                       # Ziffernknöpfe
        knopf = seite.get_by_role("button", name=ziffer, exact=True)
        if not await knopf.count():
            return False
        await knopf.first.click()
        await asyncio.sleep(0.15)
    return True


async def noch_beim_login(seite, anmelde_adresse: str, name: str) -> bool:
    """Login-Seite, oder sie wird woanders noch gezeigt: der Name als Knopf oder ein PIN-Feld ist zu sehen."""
    if auf_login_seite(seite, anmelde_adresse):
        return True
    try:
        return bool(await seite.get_by_role("button", name=name, exact=True).count() or await seite.locator(PIN_FELD).count())
    except Exception:
        return False


async def melde_an(anmelde_adresse: str, name: str, pin: str, live: live_ansicht.Live | None = None) -> dict:
    """Loggt sich mit Name und PIN ein. Gibt die Anmeldung, die Seite danach und die Bereiche des Logins zurück."""
    async with browser.oeffne(anmelde_adresse, beim_login=True) as kontext:
        seite = await kontext.new_page()
        await browser.gehe_zu(seite, anmelde_adresse)
        geschafft = await _waehle_namen(seite, name) and await _gib_pin_ein(seite, pin)
        if geschafft:
            for _ in range(WARTEN_SEKUNDEN * 2):
                await asyncio.sleep(0.5)
                if not await noch_beim_login(seite, anmelde_adresse, name):
                    break
            await browser.warte_auf_ruhe(seite)
        if await noch_beim_login(seite, anmelde_adresse, name):
            if live is None:
                meldung = "Die Anmeldung hat nicht geklappt. Stimmen Name und PIN?" if geschafft else f"Ich finde „{name}“ oder das PIN-Feld nicht."
                raise PortalFehler(meldung, await browser.bildschirmfoto(seite))

            bestaetigt = []

            async def ist_drin() -> bool:
                return bool(bestaetigt) or not await noch_beim_login(seite, anmelde_adresse, name)

            async def bin_drin() -> None:                # „Weiter“: die Person sagt, sie ist angemeldet
                bestaetigt.append(True)

            await live_ansicht.begleite(seite, live, ist_drin, bin_drin,
                                        meldung="Hier braucht es dich: Tippe im Bild auf deinen Namen, gib die PIN unten ein und tippe "
                                                "auf „Weiter“, sobald du drin bist.")
        await browser.warte_auf_ruhe(seite)
        return {"zustand": await kontext.storage_state(), "nach_dem_login": seite.url, "bereiche": sorted(kontext.bereiche)}
