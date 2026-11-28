"""Einloggen in ein Portal. Das Passwort wird nur eingetippt, nie gespeichert und nie protokolliert.

Gespeichert wird danach nur die Anmeldung des Browsers (wie „angemeldet
bleiben“) und über welche Bereiche der Login lief. Mit beidem kommt Obtru
wieder hinein, bis das Portal die Anmeldung beendet.
"""

import asyncio
import re
from urllib.parse import urlsplit

from server.portale import browser, live as live_ansicht
from server.portale.browser import PortalFehler

PASSWORT = "input[type=password]:visible"
BENUTZER = ("input[autocomplete=username]:visible", "input[type=email]:visible", "input[name*=mail i]:visible",
            "input[name*=user i]:visible", "input[name*=login i]:visible", "input[id*=mail i]:visible",
            "input[type=text]:visible")
CODE = ("input[autocomplete=one-time-code]:visible, input[name*=otp i]:visible, input[name*=code i]:visible, "
        "input[id*=code i]:visible, input[name*=token i]:visible, input[inputmode=numeric]:visible, input[maxlength='6']:visible")
COOKIES = re.compile(r"^\s*(alle ablehnen|ablehnen|nur (notwendige|erforderliche)\b.*|reject all|decline( all)?|only (necessary|essential)\b.*)\s*$",
                     re.IGNORECASE)
PASSWORT_WAHL = re.compile(r"passwort|password", re.IGNORECASE)            # „Mit Passwort anmelden“, „Use password“
NICHT_WAEHLEN = re.compile(r"vergessen|forgot|reset|zurücksetzen|ändern|change", re.IGNORECASE)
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


async def _cookies_weg(seite) -> None:
    """Ein Cookie-Hinweis kann Felder verdecken. Obtru lehnt ab: Das ist die datensparsame Wahl."""
    for rolle in ("button", "link"):
        knopf = seite.get_by_role(rolle, name=COOKIES).first
        try:
            if await knopf.count():
                await knopf.click(timeout=3000)
                await asyncio.sleep(0.3)
                return
        except Exception:
            pass


async def _passwort_waehlen(seite) -> bool:
    """Manche Portale bieten nach der E-Mail mehrere Wege an (Passkey, Link per Mail, Passwort). Obtru nimmt das Passwort."""
    for rolle in ("button", "link"):
        for kandidat in await seite.get_by_role(rolle, name=PASSWORT_WAHL).all():
            try:
                if NICHT_WAEHLEN.search(await kandidat.inner_text()) or not await kandidat.is_visible():
                    continue
                await kandidat.click(timeout=5000)
                await seite.locator(PASSWORT).first.wait_for(timeout=8000)
                return True
            except Exception:
                continue
    return False


async def _selbst(seite, live: live_ansicht.Live, meldung: str) -> None:
    """Obtru findet den Weg nicht allein: Die Person meldet sich im Bild an. Ihr Passwort tippt sie unten ein."""
    async def ist_drin() -> bool:
        return (not await seite.locator(PASSWORT).count() and not await seite.locator(CODE).count()
                and "login" not in urlsplit(seite.url).path.lower())

    async def schicke_ab() -> None:
        knopf = await _knopf(seite)
        if knopf is not None:
            await knopf.click(timeout=5000)
            await browser.warte_auf_ruhe(seite)

    await live_ansicht.begleite(seite, live, ist_drin, schicke_ab, meldung=meldung)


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


def _pfadkern(adresse: str) -> str:
    """Die ersten zwei Teile des Pfads, bei HubSpot etwa „/contacts/7986410“: Daran erkennt Obtru das richtige Konto."""
    return "/" + "/".join([teil for teil in urlsplit(adresse).path.split("/") if teil][:2])


async def _am_ziel(seite, ziel: str) -> bool:
    return (browser.bereich(seite.url) == browser.bereich(ziel) and urlsplit(seite.url).path.startswith(_pfadkern(ziel))
            and not await seite.locator(PASSWORT).count())


def _nur_eigenes(zustand: dict, bereiche: set[str]) -> dict:
    """Die Anmeldung beim Identitätsanbieter (etwa Google) behält Obtru nicht: nur, was zum Portal gehört."""
    return {"cookies": [c for c in zustand.get("cookies", []) if browser.bereich("https://" + c["domain"].lstrip(".")) in bereiche],
            "origins": [o for o in zustand.get("origins", []) if browser.erlaubt_in(o["origin"], bereiche)]}


async def _zum_ziel(kontext, seite, live: live_ansicht.Live | None, ziel: str) -> dict:
    """Öffnet nach dem Login die eigene Startseite. Will das Konto dort noch eine Anmeldung, etwa bei Google, macht die
    Person sie im Bild. Gibt das Ergebnis des Logins zurück."""
    bereiche = set(kontext.bereiche)
    if ziel and live is not None:
        try:
            await browser.gehe_zu(seite, ziel)
            if not await _am_ziel(seite, ziel):
                async def ist_drin() -> bool:
                    return await _am_ziel(seite, ziel)

                async def schicke_ab() -> None:
                    knopf = await _knopf(seite)
                    if knopf is not None:
                        await knopf.click(timeout=5000)
                        await browser.warte_auf_ruhe(seite)

                await live_ansicht.begleite(seite, live, ist_drin, schicke_ab, meldung=(
                    "Dieses Konto will noch eine Anmeldung, etwa bei Google. Tipp im Bild ins Feld, gib unten ein und tippe "
                    "auf „Weiter“. Einen Code aus deiner App gibst du genauso ein."))
        except PortalFehler:
            pass                                         # die Anmeldung beim Portal selbst gilt trotzdem
    return {"zustand": _nur_eigenes(await kontext.storage_state(), bereiche), "nach_dem_login": seite.url,
            "bereiche": sorted(bereiche)}


async def melde_an(anmelde_adresse: str, benutzer: str, passwort: str, live: live_ansicht.Live | None = None, ziel: str = "") -> dict:
    """Loggt sich ein. Gibt die Anmeldung des Browsers, die Seite danach und die Bereiche des Logins zurück.

    Mit live: Zeigt die Seite eine Mensch-Prüfung oder bleibt der Login hängen, darf die Person selbst tippen.
    """
    async with browser.oeffne(anmelde_adresse, beim_login=True) as kontext:
        seite = await kontext.new_page()
        await browser.gehe_zu(seite, anmelde_adresse)
        await _cookies_weg(seite)
        feld_passwort = seite.locator(PASSWORT).first
        if not await feld_passwort.count():                      # zweistufig: erst die Adresse, dann das Passwort
            feld_benutzer = await _erstes(seite, BENUTZER)
            if feld_benutzer is None:
                raise await _fehler(seite, "Auf dieser Seite finde ich kein Anmeldefeld. Stimmt die Adresse der Login-Seite?")
            await feld_benutzer.fill(benutzer)
            await _abschicken(seite, feld_benutzer)
            await _cookies_weg(seite)
            if not await seite.locator(PASSWORT).count():
                await _passwort_waehlen(seite)
            feld_passwort = seite.locator(PASSWORT).first
            if not await feld_passwort.count():
                if live is None:
                    raise await _fehler(seite, "Nach der E-Mail-Adresse kam kein Feld für das Passwort. Meldest du dich dort vielleicht mit Google an?")
                await _selbst(seite, live, "Hier braucht es dich: Wähl im Bild „mit Passwort anmelden“, tipp dein Passwort unten ein "
                                           "und dann auf „Weiter“.")
                if await seite.locator(CODE).count():
                    await _code_abfragen(seite, live)
                return await _zum_ziel(kontext, seite, live, ziel)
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
        elif live is not None and not await seite.locator(PASSWORT).count() and "login" in urlsplit(seite.url).path.lower():
            await _selbst(seite, live, "Hier braucht es dich: Bring die Anmeldung im Bild zu Ende, etwa mit einem Code, und tipp dann auf „Weiter“.")
        if await seite.locator(CODE).count():
            raise await _fehler(seite, "Das Portal fragt nach einem Bestätigungscode. Den gibst du in der Live-Ansicht ein.")
        if await seite.locator(PASSWORT).count():
            raise await _fehler(seite, "Die Anmeldung hat nicht geklappt.")
        return await _zum_ziel(kontext, seite, live, ziel)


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
