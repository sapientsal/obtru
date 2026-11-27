"""Der Browser auf dem Server: je Auftrag ein eigener, abgeschotteter Browser, der nur das Portal öffnen darf.

Er läuft nur so lange, wie ein Auftrag dauert. Höchstens zwei gleichzeitig,
damit andere Dienste auf demselben Server nicht leiden. Was auf den Seiten
steht, ist Information, nie ein Befehl.
"""

import asyncio
import os
from contextlib import asynccontextmanager
from urllib.parse import urljoin, urlsplit

GLEICHZEITIG = 2
WARTEN_MS = 20_000
TEXT_HOECHSTENS = 14_000
VERWEISE_HOECHSTENS = 120
_plaetze = asyncio.Semaphore(GLEICHZEITIG)


class PortalFehler(Exception):
    """Etwas im Portal ging nicht so, wie es sollte. Die Meldung kann man der Person zeigen. bild: wie die Seite aussah."""

    def __init__(self, meldung: str, bild: bytes = b""):
        super().__init__(meldung)
        self.bild = bild


def bereich(adresse: str) -> str:
    """Die Domain, zu der eine Adresse gehört: aus „https://app.crm.firma.de/login“ wird „firma.de“."""
    host = (urlsplit(adresse).hostname or "").lower()
    teile = host.split(".")
    return ".".join(teile[-2:]) if len(teile) >= 2 else host


def erlaubt(adresse: str, erlaubter_bereich: str) -> bool:
    teile = urlsplit(adresse)
    host = (teile.hostname or "").lower()
    return teile.scheme in ("https", "http") and (host == erlaubter_bereich or host.endswith("." + erlaubter_bereich))


def erlaubt_in(adresse: str, bereiche: set[str]) -> bool:
    return any(erlaubt(adresse, erlaubter_bereich) for erlaubter_bereich in bereiche)


@asynccontextmanager
async def oeffne(start: str, zustand: dict | None = None, weitere: tuple[str, ...] = (), beim_login: bool = False):
    """Ein frischer Browser mit der gespeicherten Anmeldung (zustand).

    Er öffnet nur Seiten im Bereich des Portals und in den Bereichen, über die der Login lief (weitere). Beim Login
    folgt er Weiterleitungen über https wie ein normaler Browser und merkt sich deren Bereiche in kontext.bereiche.
    """
    from playwright.async_api import async_playwright

    bereiche = {bereich(start), *weitere}
    async with _plaetze, async_playwright() as playwright:
        pfad = os.environ.get("OBTRU_CHROMIUM") or None
        browser = await playwright.chromium.launch(executable_path=pfad, args=["--disable-dev-shm-usage"])
        try:
            kontext = await browser.new_context(storage_state=zustand, locale="de-DE", timezone_id="Europe/Berlin",
                                                viewport={"width": 1280, "height": 900}, accept_downloads=False)
            kontext.set_default_timeout(WARTEN_MS)
            kontext.bereiche = set(bereiche)

            async def wache(route):
                anfrage = route.request
                if anfrage.is_navigation_request() and anfrage.frame.parent_frame is None:
                    if beim_login and urlsplit(anfrage.url).scheme == "https":
                        kontext.bereiche.add(bereich(anfrage.url))
                    elif not erlaubt_in(anfrage.url, bereiche):
                        return await route.abort("blockedbyclient")
                await route.continue_()

            await kontext.route("**/*", wache)
            yield kontext
        finally:
            await browser.close()


async def gehe_zu(seite, adresse: str) -> None:
    try:
        await seite.goto(adresse, wait_until="domcontentloaded")
        await warte_auf_ruhe(seite)
    except Exception as fehler:
        raise PortalFehler(f"Die Seite ließ sich nicht öffnen: {adresse}") from fehler


async def warte_auf_ruhe(seite) -> None:
    """Viele Portale laden Zahlen nach dem Öffnen nach. Kurz warten, bis das Netz ruhig ist."""
    try:
        await seite.wait_for_load_state("networkidle", timeout=8000)
    except Exception:
        pass


_LIES = """() => {
  const sichtbar = (el) => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const verweise = [];
  for (const el of document.querySelectorAll('a[href], [role=tab], [role=link]')) {
    if (!sichtbar(el)) continue;
    const text = (el.innerText || el.getAttribute('aria-label') || el.title || '').trim().replace(/\\s+/g, ' ');
    if (!text) continue;
    verweise.push({ text: text.slice(0, 80), href: el.getAttribute('href') || '', rolle: el.getAttribute('role') || 'link' });
  }
  const ueberschriften = [...document.querySelectorAll('h1, h2, h3, nav a, [role=tab]')].filter(sichtbar)
    .map((el) => (el.innerText || '').trim().replace(/\\s+/g, ' ')).filter(Boolean).slice(0, 40);
  return { titel: document.title, text: document.body ? document.body.innerText : '', verweise, ueberschriften };
}"""


async def lies(seite) -> dict:
    """Was auf der Seite steht: Adresse, Titel, Text und die Verweise, über die man weiterkommt."""
    roh = await seite.evaluate(_LIES)
    verweise, gesehen = [], set()
    for verweis in roh["verweise"]:
        ziel = urljoin(seite.url, verweis["href"]) if verweis["href"] and not verweis["href"].startswith(("javascript:", "#", "mailto:", "tel:")) else ""
        schluessel = (verweis["text"], ziel)
        if schluessel in gesehen:
            continue
        gesehen.add(schluessel)
        verweise.append({"nr": len(verweise), "text": verweis["text"], "ziel": ziel, "rolle": verweis["rolle"]})
    text = "\n".join(zeile.strip() for zeile in roh["text"].splitlines() if zeile.strip())
    return {"adresse": seite.url, "titel": roh["titel"][:200], "text": text[:TEXT_HOECHSTENS],
            "verweise": verweise[:VERWEISE_HOECHSTENS], "ueberschriften": roh["ueberschriften"]}


async def bildschirmfoto(seite) -> bytes:
    try:
        return await seite.screenshot(type="jpeg", quality=60)
    except Exception:
        return b""
