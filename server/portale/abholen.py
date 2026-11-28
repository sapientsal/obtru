"""Im Hintergrund regelmäßig abholen: Obtru öffnet jedes verbundene Portal und liest die Startseite und die wichtigen Seiten.

Dafür braucht er keine KI. Er hält dabei die Anmeldung frisch und hat den
letzten Stand parat, wenn jemand fragt. Er liest nur, er klickt nichts.
"""

import asyncio

from server.agenten import tuer as agenten
from server.anbindungen import tuer as anbindungen
from server.kern.tuer import protokolliere
from server.portale import ablage, ablauf, anmelden, browser, pin
from server.portale.browser import PortalFehler

SEITEN_HOECHSTENS = 8
PAUSE_SEKUNDEN = 1.0                   # in ruhigem Tempo, nicht im Sekundentakt
_laeuft: set = set()


async def _hole_portal(konto: dict, portal: ablauf.Portal) -> int:
    sitzung = await asyncio.to_thread(anbindungen.verbindungs_marken, konto, portal.adapter)
    if sitzung is None:
        return 0
    wichtige = await asyncio.to_thread(ablage.karte, konto, portal.id, True)
    eintraege = [{"adresse": sitzung["adresse"], "weg": []}, *(e for e in wichtige if e["adresse"] != sitzung["adresse"])][:SEITEN_HOECHSTENS]
    gelesen = 0
    async with browser.oeffne(sitzung["adresse"], sitzung["zustand"], tuple(sitzung.get("bereiche", ()))) as kontext:
        seite = await kontext.new_page()
        for eintrag in eintraege:
            try:
                await browser.oeffne_seite(seite, sitzung["adresse"], eintrag, kontext.bereiche)
            except PortalFehler:
                continue                               # die Seite gibt es so nicht mehr; beim nächsten Fragen sucht Obtru neu
            login = sitzung.get("anmelde_adresse", "")
            abgemeldet = not await anmelden.noch_angemeldet(seite) or (
                sitzung.get("art") == "name_pin" and not pin.auf_login_seite_ist_start(sitzung["adresse"], login)
                and pin.auf_login_seite(seite, login))
            if abgemeldet:
                raise PortalFehler(f"{portal.name} will dich neu sehen. Melde dich unter Anbindungen noch einmal an.")
            inhalt = await browser.lies(seite)
            await asyncio.to_thread(ablage.speichere_stand, konto, portal.id, eintrag["adresse"], inhalt["titel"], inhalt["text"])
            gelesen += 1
            await asyncio.sleep(PAUSE_SEKUNDEN)
        zustand = await kontext.storage_state()
    await asyncio.to_thread(anbindungen.setze_verbindungs_marken, konto, portal.adapter, {**sitzung, "zustand": zustand})
    return gelesen


async def hole_ab(konto: dict) -> dict:
    """Für den Hintergrundlauf: alle verbundenen Portale einer Person. Gibt zurück, wie viele Seiten je Portal gelesen wurden."""
    if konto["id"] in _laeuft:
        return {}
    _laeuft.add(konto["id"])
    ergebnis = {}
    try:
        for portal in await asyncio.to_thread(ablauf.verbunden, konto):
            if not await asyncio.to_thread(ablage.karte, konto, portal.id, True) and ablauf.erkundung(konto, portal) is None:
                ablauf.starte_erkunden(konto, portal)          # noch nie kennengelernt: das zuerst
                ergebnis[portal.id] = 0
                continue
            async with agenten.lauf(konto, "browser", f"{portal.name} lesen (stündlich)") as lauf:
                try:
                    ergebnis[portal.id] = await _hole_portal(konto, portal)
                    await asyncio.to_thread(anbindungen.melde_verbindung, konto, portal.adapter, "", True)
                    lauf.ergebnis, lauf.vergessen = f"{ergebnis[portal.id]} Seiten gelesen.", True   # Routine: nur Fehler bleiben stehen
                except PortalFehler as fehler:
                    ergebnis[portal.id] = 0
                    lauf.fehler = str(fehler)
                    await asyncio.to_thread(anbindungen.melde_verbindung, konto, portal.adapter, str(fehler))
                except Exception as fehler:
                    ergebnis[portal.id] = 0
                    lauf.fehler = f"Beim Lesen ging etwas schief ({type(fehler).__name__})"
            await asyncio.to_thread(protokolliere, konto["firma_id"], "portale", "abgeholt", konto["id"],
                                    einzelheiten={"portal": portal.id, "seiten": ergebnis[portal.id]})
    finally:
        _laeuft.discard(konto["id"])
    return ergebnis
