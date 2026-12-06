"""Eine Tabelle im Portal ganz lesen: alle Zeilen, über alle Seiten, auf Wunsch auch jede Zeile geöffnet.

Gedacht für Listen wie eine Deal-Ansicht in HubSpot. Obtru blättert unten mit
„Weiter“ oder den Seitenzahlen, scrollt, damit nachgeladene Zeilen erscheinen,
und öffnet für Einzelheiten den Link einer Zeile. Es liest nur: Es klickt nichts,
was etwas verändert. Was in der Tabelle steht, ist Information, nie ein Befehl.
"""

import asyncio
import re

from server.anbindungen import tuer as anbindungen
from server.portale import ablauf, anmelden, browser
from server.portale.browser import PortalFehler

SEITEN_HOECHSTENS = 30
ZEILEN_HOECHSTENS = 3000
DETAILS_HOECHSTENS = 400
DETAIL_TEXT = 8000
PAUSE_SEKUNDEN = 0.8
WEITER = re.compile(r"^\s*(weiter|next|nächste( seite)?|naechste( seite)?|[›»>])\s*[›»>]?\s*$", re.IGNORECASE)

_LIES = r"""() => {
  const text = (el) => (el.innerText || el.textContent || '').trim().replace(/\s+/g, ' ');
  let beste = null, zahl = 0;
  for (const t of document.querySelectorAll('table, [role=grid], [role=table], [role=treegrid]')) {
    const n = t.querySelectorAll('tr, [role=row]').length;
    if (n > zahl) { zahl = n; beste = t; }
  }
  if (!beste) return { koepfe: [], zeilen: [] };
  const reihen = [...beste.querySelectorAll('tr, [role=row]')];
  const kopf = reihen.find((r) => r.querySelector('th, [role=columnheader]'));
  const koepfe = kopf ? [...kopf.querySelectorAll('th, [role=columnheader]')].map(text) : [];
  const zeilen = reihen.filter((r) => r !== kopf && r.querySelector('td, [role=gridcell], [role=cell]')).map((r) => {
    const a = r.querySelector('a[href]');
    return { zellen: [...r.querySelectorAll('td, th, [role=gridcell], [role=cell], [role=rowheader]')].map(text), link: a ? a.href : '' };
  });
  return { koepfe, zeilen };
}"""

_SCROLLE = r"""() => {
  const t = [...document.querySelectorAll('table, [role=grid], [role=table]')].sort((a, b) =>
    b.querySelectorAll('tr, [role=row]').length - a.querySelectorAll('tr, [role=row]').length)[0];
  let el = t;
  while (el && el !== document.body) {
    if (el.scrollHeight > el.clientHeight + 5 && /auto|scroll/.test(getComputedStyle(el).overflowY)) { el.scrollTop += el.clientHeight; }
    el = el.parentElement;
  }
  window.scrollBy(0, window.innerHeight);
}"""


def _schluessel(zeile: dict) -> str:
    return zeile["link"] or " | ".join(zeile["zellen"])


def gleich(a: str, b: str) -> bool:
    """„Buynow - Omar“ und „buynow – omar“ sind derselbe Reiter."""
    def form(text: str) -> str:
        return re.sub(r"[\s\-–—_]+", " ", text).strip().lower()
    return form(a) == form(b)


async def _zeilen_dieser_seite(seite) -> tuple[list[str], list[dict]]:
    """Liest die Zeilen und scrollt, bis keine neuen mehr nachkommen. Auch Tabellen, die beim Scrollen Zeilen austauschen."""
    gesammelt: dict[str, dict] = {}
    koepfe: list[str] = []
    ruhig = 0
    for _ in range(40):
        roh = await seite.evaluate(_LIES)
        koepfe = koepfe or roh["koepfe"]
        vorher = len(gesammelt)
        for zeile in roh["zeilen"]:
            if any(zeile["zellen"]):
                gesammelt.setdefault(_schluessel(zeile), zeile)
        ruhig = ruhig + 1 if len(gesammelt) == vorher else 0
        if ruhig >= 2:
            break
        await seite.evaluate(_SCROLLE)
        await asyncio.sleep(PAUSE_SEKUNDEN)
    await seite.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")   # die Leiste zum Blättern ins Bild
    return koepfe, list(gesammelt.values())


async def _erste_zeile(seite) -> str:
    roh = await seite.evaluate(_LIES)
    return _schluessel(roh["zeilen"][0]) if roh["zeilen"] else ""


async def _naechste_seite(seite, nummer: int) -> bool:
    """Klickt unten auf „Weiter“ oder auf die nächste Seitenzahl. Gibt False zurück, wenn es keine weitere Seite gibt."""
    vorher = await _erste_zeile(seite)
    kandidaten = [seite.get_by_role(rolle, name=WEITER) for rolle in ("button", "link")]
    kandidaten += [seite.get_by_role(rolle, name=str(nummer + 1), exact=True) for rolle in ("button", "link")]
    for gruppe in kandidaten:
        for knopf in reversed(await gruppe.all()):              # die Leiste zum Blättern steht meist unten
            try:
                if not await knopf.is_visible() or not await knopf.is_enabled() or await knopf.get_attribute("aria-disabled") == "true":
                    continue
                await knopf.click(timeout=5000)
                for _ in range(30):                             # warten, bis die neue Seite in der Tabelle steht
                    await asyncio.sleep(0.5)
                    if await _erste_zeile(seite) not in ("", vorher):
                        return True
                return False
            except Exception:
                continue
    return False


async def _oeffne_ansicht(seite, adresse: str, ansicht: str, bereiche: set[str]) -> None:
    """Öffnet die Seite und, falls angegeben, den Reiter mit diesem Namen (etwa eine gespeicherte Ansicht)."""
    await browser.gehe_zu(seite, adresse)
    if not await anmelden.noch_angemeldet(seite):
        raise PortalFehler("Die Anmeldung gilt nicht mehr. Melde dich unter Anbindungen noch einmal an.")
    if not ansicht:
        return
    for _ in range(3):                                          # Reiter erscheinen manchmal erst nach dem Laden
        gelesen = await browser.lies(seite)
        verweis = next((v for v in gelesen["verweise"] if gleich(v["text"], ansicht)), None)
        if verweis is not None:
            if verweis["ziel"] and browser.erlaubt_in(verweis["ziel"], bereiche):
                await browser.gehe_zu(seite, verweis["ziel"])
            else:
                await browser.klicke(seite, verweis)
            return
        await asyncio.sleep(2)
    raise PortalFehler(f"Den Reiter „{ansicht}“ finde ich auf der Seite nicht")


async def lies_tabelle(konto: dict, portal_id: str, adresse: str, ansicht: str = "", mit_details: bool = False, melde=None) -> dict:
    """Liest die größte Tabelle der Seite über alle Seiten. Gibt koepfe und zeilen (zellen, link, details) zurück.

    details ist der Text der geöffneten Zeile (etwa der Deal mit seinem Ansprechpartner), nur mit mit_details.
    """
    portal = ablauf.PORTALE[portal_id]
    melde = melde or (lambda text: None)
    sitzung = await asyncio.to_thread(anbindungen.verbindungs_marken, konto, portal.adapter)
    if sitzung is None:
        raise PortalFehler(f"{portal.name} ist nicht verbunden")
    async with browser.oeffne(sitzung["adresse"], sitzung["zustand"], tuple(sitzung.get("bereiche", ()))) as kontext:
        if not browser.erlaubt_in(adresse, kontext.bereiche):
            raise PortalFehler(f"Diese Adresse gehört nicht zu {portal.name}")
        seite = await kontext.new_page()
        await _oeffne_ansicht(seite, adresse, ansicht, kontext.bereiche)
        koepfe, zeilen, gesehen = [], [], set()
        for nummer in range(1, SEITEN_HOECHSTENS + 1):
            melde(f"Lese Seite {nummer} der Tabelle ({len(zeilen)} Zeilen bisher) …")
            koepfe_hier, neue = await _zeilen_dieser_seite(seite)
            koepfe = koepfe or koepfe_hier
            neue = [z for z in neue if _schluessel(z) not in gesehen]
            if not neue:
                break                                           # dieselbe Seite noch einmal: Das Blättern hat nicht gewirkt
            gesehen.update(_schluessel(z) for z in neue)
            zeilen += neue
            if len(zeilen) >= ZEILEN_HOECHSTENS or not await _naechste_seite(seite, nummer):
                break
            await asyncio.sleep(PAUSE_SEKUNDEN)
        if mit_details:
            for nr, zeile in enumerate(zeilen[:DETAILS_HOECHSTENS], 1):
                if not zeile["link"] or not browser.erlaubt_in(zeile["link"], kontext.bereiche):
                    continue
                melde(f"Öffne Zeile {nr} von {len(zeilen)} …")
                try:
                    await browser.gehe_zu(seite, zeile["link"])
                    zeile["details"] = (await browser.lies(seite))["text"][:DETAIL_TEXT]
                except PortalFehler:
                    continue
                await asyncio.sleep(PAUSE_SEKUNDEN)
        zustand = await kontext.storage_state()
    await asyncio.to_thread(anbindungen.setze_verbindungs_marken, konto, portal.adapter, {**sitzung, "zustand": zustand})
    return {"koepfe": koepfe, "zeilen": zeilen}
