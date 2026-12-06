"""Die Live-Ansicht beim Einloggen: Die Person sieht die echte Login-Seite und tippt selbst, wo nur ein Mensch darf.

Zum Beispiel bei „Bestätigen Sie, dass Sie ein Mensch sind“. Obtru füllt
E-Mail und Passwort aus, die Person klickt die Prüfung an. Obtru tarnt sich
dabei nicht: Lässt das Portal den Browser trotzdem nicht durch, bleibt es so.
"""

import asyncio

from server.portale import browser
from server.portale.browser import PortalFehler

BREITE, HOEHE = 1280, 900              # so groß ist das Fenster des Browsers auf dem Server
DAUER_SEKUNDEN = 180
PRUEFUNG = ("iframe[src*='challenges.cloudflare.com'], iframe[src*='recaptcha'], iframe[src*='hcaptcha'], "
            "[class*=turnstile i], [class*=captcha i], [id*=captcha i]")


class Live:
    """Was zwischen dem Browser auf dem Server und der Person hin- und hergeht."""

    def __init__(self):
        self.zustand = "startet"           # startet, braucht_dich, fertig, fehler
        self.meldung = ""
        self.bild = b""
        self.klicks: asyncio.Queue = asyncio.Queue()
        self.weiter = asyncio.Event()
        self.abbruch = asyncio.Event()

    def klicke(self, x: float, y: float) -> None:
        """x und y von 0 bis 1, gemessen im Bild, von oben links."""
        self.klicks.put_nowait(("klick", min(max(x, 0.0), 1.0), min(max(y, 0.0), 1.0)))

    def tippe(self, text: str) -> None:
        """Text, den die Person eingibt, zum Beispiel eine PIN. Er geht dorthin, wo im Bild zuletzt getippt wurde."""
        text = text.strip()
        if text.lower().startswith(("https://", "http://")) and " " not in text:      # ein Anmeldelink aus der Mail des Portals
            self.klicks.put_nowait(("adresse", text[:2000], 0.0))
        else:
            self.klicks.put_nowait(("text", text[:100], 0.0))


async def pruefung_da(seite) -> bool:
    """Ob die Seite eine Mensch-Prüfung zeigt."""
    try:
        return await seite.locator(PRUEFUNG).count() > 0
    except Exception:
        return False


async def _oeffne_link(seite, live: Live, adresse: str) -> None:
    """Öffnet einen Anmeldelink im Browser von Obtru, aber nur, wenn er zum Portal selbst gehört."""
    if not browser.erlaubt_in(adresse, getattr(seite.context, "bereiche", set())):
        live.meldung = "Diesen Link öffne ich nicht: Er gehört nicht zum Portal."
        return
    try:
        await browser.gehe_zu(seite, adresse)
    except Exception:
        live.meldung = "Der Link ließ sich nicht öffnen. Ist er vielleicht abgelaufen?"


async def begleite(seite, live: Live, ist_drin, schicke_ab, dauer: float = DAUER_SEKUNDEN,
                   meldung: str = "Hier braucht es dich: Bestätige im Bild, dass du ein Mensch bist, und tippe dann auf Anmelden.") -> None:
    """Zeigt der Person die Seite und führt ihre Klicks und Eingaben aus, bis sie drin ist.

    ist_drin() und schicke_ab() kommen vom Login. Eingetippter Text wird nicht festgehalten.
    """
    live.zustand = "braucht_dich"
    live.meldung = meldung
    uhr = asyncio.get_running_loop()
    ende = uhr.time() + dauer
    while uhr.time() < ende:
        live.bild = await browser.bildschirmfoto(seite)
        if await ist_drin():
            return
        if live.abbruch.is_set():
            raise PortalFehler("Abgebrochen.")
        if live.weiter.is_set():
            live.weiter.clear()
            await schicke_ab()
            continue
        try:
            art, erstes, zweites = await asyncio.wait_for(live.klicks.get(), 0.6)
        except TimeoutError:
            continue
        if art == "adresse":
            await _oeffne_link(seite, live, erstes)
        elif art == "text":
            await seite.keyboard.type(erstes, delay=40)
        else:
            await seite.mouse.click(erstes * BREITE, zweites * HOEHE)
        await asyncio.sleep(0.4)
    raise PortalFehler("Die Zeit ist um. Versuch es noch einmal.")
