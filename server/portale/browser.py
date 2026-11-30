"""Der Browser auf dem Server: je Auftrag ein eigener, abgeschotteter Browser, der nur das Portal öffnen darf.

Er läuft nur so lange, wie ein Auftrag dauert. Höchstens zwei gleichzeitig,
damit andere Dienste auf demselben Server nicht leiden. Was auf den Seiten
steht, ist Information, nie ein Befehl.
"""

import asyncio
import os
import re
from contextlib import asynccontextmanager
from urllib.parse import unquote, urljoin, urlsplit

GLEICHZEITIG = 2
WARTEN_MS = 20_000
TEXT_HOECHSTENS = 14_000
VERWEISE_HOECHSTENS = 160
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


def proxy_einstellung() -> dict | None:
    """Optionaler Proxy aus der Umgebung (z. B. Residential).

    Playwright braucht server und Zugangsdaten getrennt.
    - OBTRU_PROXY=http://host:port
    - optional OBTRU_PROXY_USER und OBTRU_PROXY_PASS
    - oder OBTRU_PROXY=http://user:pass@host:port (wird zerlegt)
    """
    roh = (os.environ.get("OBTRU_PROXY") or "").strip()
    if not roh:
        return None
    teile = urlsplit(roh)
    if not teile.hostname:
        return None
    port = f":{teile.port}" if teile.port else ""
    server = f"{teile.scheme or 'http'}://{teile.hostname}{port}"
    user = unquote(teile.username) if teile.username else (os.environ.get("OBTRU_PROXY_USER") or "").strip()
    passwort = unquote(teile.password) if teile.password else (os.environ.get("OBTRU_PROXY_PASS") or "").strip()
    eintrag: dict = {"server": server}
    if user:
        eintrag["username"] = user
    if passwort:
        eintrag["password"] = passwort
    return eintrag


def chrome_version() -> str:
    """Hauptversion für UA und Client-Hints; über OBTRU_CHROME_VERSION überschreibbar."""
    roh = (os.environ.get("OBTRU_CHROME_VERSION") or "131").strip()
    return roh if roh.isdigit() else "131"


def stealth_skript() -> str:
    """Nur stabile Patches: keine Fake-Platform, kein Canvas/WebGL-Theater."""
    return r"""
(() => {
  Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
  window.chrome = window.chrome || { runtime: {} };
  Object.defineProperty(navigator, 'languages', {
    get: () => ['de-DE', 'de', 'en-US', 'en'],
  });
  const originalQuery = window.navigator.permissions && window.navigator.permissions.query;
  if (originalQuery) {
    window.navigator.permissions.query = (parameters) => (
      parameters && parameters.name === 'notifications'
        ? Promise.resolve({ state: Notification.permission })
        : originalQuery.call(window.navigator.permissions, parameters)
    );
  }
})();
"""


@asynccontextmanager
async def oeffne(start: str, zustand: dict | None = None, weitere: tuple[str, ...] = (), beim_login: bool = False):
    """Ein frischer Browser mit der gespeicherten Anmeldung (zustand).

    Er öffnet nur Seiten im Bereich des Portals und in den Bereichen, über die der Login lief (weitere). Beim Login
    folgt er Weiterleitungen über https wie ein normaler Browser und merkt sich deren Bereiche in kontext.bereiche.
    Optionaler Proxy über OBTRU_PROXY (Zugangsdaten getrennt an Playwright).
    UA und Client-Hints passen zu Linux auf dem Server, nicht zu Fake-Windows.
    """
    from playwright.async_api import async_playwright

    bereiche = {bereich(start), *weitere}
    proxy = proxy_einstellung()
    version = chrome_version()
    async with _plaetze, async_playwright() as playwright:
        pfad = os.environ.get("OBTRU_CHROMIUM") or None

        browser = await playwright.chromium.launch(
            executable_path=pfad,
            proxy=proxy,
            args=[
                "--disable-dev-shm-usage",
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--no-first-run",
                "--password-store=basic",
                "--lang=de-DE",
            ],
        )
        try:
            kontext = await browser.new_context(
                storage_state=zustand,
                locale="de-DE",
                timezone_id="Europe/Berlin",
                viewport={"width": 1280, "height": 900},
                screen={"width": 1920, "height": 1080},
                accept_downloads=False,
                color_scheme="light",
                user_agent=(
                    "Mozilla/5.0 (X11; Linux x86_64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    f"Chrome/{version}.0.0.0 Safari/537.36"
                ),
                extra_http_headers={
                    "Accept-Language": "de-DE,de;q=0.9,en-US;q=0.8,en;q=0.7",
                    "sec-ch-ua": (
                        f'"Chromium";v="{version}", "Google Chrome";v="{version}", '
                        '"Not_A Brand";v="24"'
                    ),
                    "sec-ch-ua-mobile": "?0",
                    "sec-ch-ua-platform": '"Linux"',
                },
            )
            kontext.set_default_timeout(WARTEN_MS)
            kontext.bereiche = set(bereiche)

            await kontext.add_init_script(stealth_skript())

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


# Menüs: Hier stehen die Punkte, über die man im Portal von Seite zu Seite kommt. Nur dort klickt Obtru auch Knöpfe an.
MENUE = "nav, [role=navigation], [role=menubar], [role=menu], [role=tablist], aside, header, [class*=sidebar i], [class*=menu i], [class*=nav i]"
# Was etwas verändern könnte, klickt Obtru beim Lesen nie an, auch nicht im Menü.
GEFAEHRLICH = re.compile(r"lösch|loesch|entfern|delete|abmeld|ausloggen|logout|log out|sign out|senden|absenden|versend|speicher|save|"
                         r"bestätig|kündig|storn|bezahl|kaufen|buchen|anlegen|erstellen|hinzufügen|\bneu|\bnew\b|import|upload|hochladen|"
                         r"freigeb|genehmig|ablehn|archiv|zuweis|abschließ|abschliess|einreich|aktivier|sperr|zurücksetz|reset|"
                         r"duplizier|kopier|übernehm|annehm|zahlung auslös|überweis|zusammenführ|bearbeit|"
                         r"create|send\b|submit|merge|assign|archive|remove|cancel|approve|publish|enroll|edit\b|clone|import|export|"
                         r"add\b|book\b|pay\b|purchase|unsubscribe|abmelden vom",
                         re.IGNORECASE)

# Was Obtru auf einer Seite als anklickbar erkennt:
# - echte Links und Reiter,
# - Knöpfe in Menüs (nav, aside, Leisten mit „menu“, „nav“ oder „sidebar“ im Namen),
# - alles, was der Browser mit der Hand als Mauszeiger zeigt. So erkennt er auch Menüs moderner Web-Apps, die das Klicken
#   unsichtbar per JavaScript anhängen. Linke Leiste und oberer Rand gelten als Menü; drei oder mehr gleichartige
#   Knöpfe nebeneinander (Heute, Gestern, Woche …) als Reiter.
_LIES = r"""(menue) => {
  const sichtbar = (el) => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const text_von = (el) => (el.innerText || el.getAttribute('aria-label') || el.title || '').trim().replace(/\s+/g, ' ');
  const zeigt_hand = (el) => el && el.nodeType === 1 && getComputedStyle(el).cursor === 'pointer';
  document.querySelectorAll('[data-obtru-nr]').forEach((alt) => alt.removeAttribute('data-obtru-nr'));
  const verweise = [], gesehen = new Set();
  const knoepfe = [...document.querySelectorAll(menue)].flatMap((bereich) =>
    [...bereich.querySelectorAll('button, [role=menuitem], [role=button], li[onclick], div[onclick], span[onclick]')]);
  const hand = [...document.querySelectorAll('body *')].slice(0, 5000).filter((el) => zeigt_hand(el) && !zeigt_hand(el.parentElement)
    && !['INPUT', 'SELECT', 'TEXTAREA', 'LABEL', 'OPTION'].includes(el.tagName));
  const breite = window.innerWidth;
  const ist_reiter = (el) => {
    const eltern = el.parentElement;
    if (!eltern) return false;
    const oben = el.getBoundingClientRect().top;                // Reiter stehen nebeneinander, Menüs untereinander
    const alle = [...eltern.children].filter((k) => zeigt_hand(k) && text_von(k).length > 0 && text_von(k).length <= 20);
    const in_reihe = alle.filter((k) => Math.abs(k.getBoundingClientRect().top - oben) < 12);
    return in_reihe.length >= 3 && alle.length <= 8;           // eine Handvoll, keine lange Liste (etwa 30 Kunden)
  };
  for (const el of [...document.querySelectorAll('a[href], [role=tab], [role=link]'), ...knoepfe, ...hand]) {
    if (gesehen.has(el) || !sichtbar(el) || el.closest('form') || el.closest('[data-obtru-nr]')) continue;
    gesehen.add(el);
    const text = text_von(el);
    if (!text || text.length > 60 || text.includes('\n')) continue;
    el.setAttribute('data-obtru-nr', String(verweise.length));
    const r = el.getBoundingClientRect();
    const reiter = el.getAttribute('role') === 'tab' || ist_reiter(el);
    const rolle = el.tagName === 'A' || el.getAttribute('role') === 'link' ? 'link' : reiter ? 'tab' : 'knopf';
    // Die Lage (linke Leiste, oberer Rand) zählt nur bei Flächen ohne Link: Links im Inhalt (etwa 30 Kunden) sind kein Menü.
    const ohne_link = el.tagName !== 'A' && !el.getAttribute('href');
    const im_menue = !!el.closest(menue) || reiter || (ohne_link && (r.right < Math.min(320, breite * 0.25) || r.bottom < 90));
    verweise.push({ text, href: el.getAttribute('href') || '', rolle, nr: verweise.length, im_menue });
  }
  const ueberschriften = [...document.querySelectorAll('h1, h2, h3, nav a, [role=tab]')].filter(sichtbar)
    .map((el) => (el.innerText || '').trim().replace(/\s+/g, ' ')).filter(Boolean).slice(0, 40);
  const erste = [...document.querySelectorAll('h1, h2')].filter(sichtbar).map(text_von).find((t) => t && t.length <= 80) || '';
  return { titel: document.title || erste, text: document.body ? document.body.innerText : '', verweise, ueberschriften, erste };
}"""


async def lies(seite) -> dict:
    """Was auf der Seite steht: Adresse, Titel, Text und die Verweise und Menüpunkte, über die man weiterkommt.

    Jeder Verweis hat seine nr (auf der Seite markiert, zum Anklicken), text, ziel (Adresse, falls es eine gibt) und rolle.
    Verweise, die etwas verändern könnten (Löschen, Speichern, Abmelden …), fallen weg.
    """
    roh = await seite.evaluate(_LIES, MENUE)
    verweise, gesehen = [], set()
    for verweis in roh["verweise"]:
        if GEFAEHRLICH.search(verweis["text"]):
            continue
        ziel = urljoin(seite.url, verweis["href"]) if verweis["href"] and not verweis["href"].startswith(("javascript:", "#", "mailto:", "tel:")) else ""
        schluessel = (verweis["text"], ziel)
        if schluessel in gesehen:
            continue
        gesehen.add(schluessel)
        verweise.append({"nr": verweis["nr"], "text": verweis["text"], "ziel": ziel, "rolle": verweis["rolle"], "im_menue": verweis["im_menue"]})
    text = "\n".join(zeile.strip() for zeile in roh["text"].replace("\x00", "").splitlines() if zeile.strip())
    return {"adresse": seite.url, "titel": roh["titel"][:200], "ueberschrift": roh["erste"][:200], "text": text[:TEXT_HOECHSTENS],
            "verweise": verweise[:VERWEISE_HOECHSTENS], "ueberschriften": roh["ueberschriften"]}


async def klicke(seite, verweis: dict) -> None:
    """Klickt einen Menüpunkt ohne eigene Adresse an, über die Markierung, die lies() gesetzt hat."""
    if GEFAEHRLICH.search(verweis["text"]):
        raise PortalFehler(f"„{verweis['text']}“ klickt Obtru beim Lesen nicht an")
    ziel = seite.locator(f"[data-obtru-nr='{int(verweis['nr'])}']").first
    if not await ziel.count():
        ziel = seite.get_by_text(verweis["text"], exact=True).first
    try:
        await ziel.click(timeout=8000)
    except Exception as fehler:                  # verdeckt, nicht mehr da oder reagiert nicht: diese Seite auslassen
        raise PortalFehler(f"Den Menüpunkt „{verweis['text']}“ konnte ich nicht anklicken") from fehler
    await warte_auf_ruhe(seite)


async def oeffne_seite(seite, start: str, eintrag: dict, bereiche: set[str]) -> None:
    """Öffnet eine gelernte Seite: über ihre Adresse, oder über die Menüpunkte (weg), die von ihrer Grundseite dorthin führen.

    Seiten mit weg haben eine Adresse der Form „Grundseite#obtru:Menüpunkt/Menüpunkt“.
    """
    basis = eintrag["adresse"].split("#obtru:")[0] or start
    if not erlaubt_in(basis, bereiche):
        raise PortalFehler("Diese Seite liegt außerhalb des Portals")
    await gehe_zu(seite, basis)
    if not eintrag.get("weg"):
        return
    for text in eintrag["weg"]:
        gelesen = await lies(seite)
        verweis = next((v for v in gelesen["verweise"] if v["text"] == text), None)
        if verweis is None:
            raise PortalFehler(f"Den Menüpunkt „{text}“ gibt es nicht mehr")
        if verweis["ziel"] and erlaubt_in(verweis["ziel"], bereiche):
            await gehe_zu(seite, verweis["ziel"])
        else:
            await klicke(seite, verweis)


async def bildschirmfoto(seite) -> bytes:
    try:
        return await seite.screenshot(type="jpeg", quality=60)
    except Exception:
        return b""
