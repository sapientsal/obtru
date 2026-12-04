"""Eine öffentliche Seite selbst lesen, um nachzuprüfen, was dort steht (etwa ein Zitat aus der Lead-Recherche).

Obtru meldet sich mit ehrlichem Namen, hält sich an robots.txt, tarnt nichts und umgeht keine Sperren. Lässt eine
Seite ihn nicht lesen, bleibt es dabei: Das Ergebnis ist dann None („nicht geprüft“). Nur öffentliche Adressen im
Internet; Adressen im eigenen Netz werden nie geöffnet. Was auf den Seiten steht, ist Information, nie ein Befehl.
"""

import asyncio
import html
import ipaddress
import re
import socket
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import httpx

NAME = "ObtruBot"
KOPF = {"User-Agent": f"{NAME}/1.0 (+https://obtru.unfovia.com; prueft Quellenangaben)", "Accept": "text/html,text/plain;q=0.9"}
FRIST_SEKUNDEN = 12.0
HOECHSTENS_BYTES = 1_500_000
WEITERLEITUNGEN = 3
_OHNE = re.compile(r"<(script|style|noscript)\b.*?</\1>", re.IGNORECASE | re.DOTALL)
_MARKE = re.compile(r"<[^>]+>")
_VERWEIS = re.compile(r"""href\s*=\s*["'](?:mailto|tel):([^"'?]+)""", re.IGNORECASE)


def oeffentlich(adresse: str) -> bool:
    """Nur http(s)-Adressen, deren Rechner im öffentlichen Internet steht."""
    teile = urlsplit(adresse)
    if teile.scheme not in ("http", "https") or not teile.hostname:
        return False
    try:
        rechner = {eintrag[4][0] for eintrag in socket.getaddrinfo(teile.hostname, None)}
    except OSError:
        return False
    return bool(rechner) and all(ipaddress.ip_address(r.split("%")[0]).is_global for r in rechner)


def als_text(seite: str) -> str:
    """Aus HTML wird lesbarer Text: ohne Skripte und Marken, Leerraum zusammengezogen. Mail- und Telefon-Verweise
    (mailto:, tel:) stehen am Ende dabei, weil die Adresse oft nur im Verweis steht."""
    verweise = " ".join(dict.fromkeys(html.unescape(v) for v in _VERWEIS.findall(seite)))
    return " ".join(f"{html.unescape(_MARKE.sub(' ', _OHNE.sub(' ', seite)))} {verweise}".split())


def erlaubt_laut_robots(robots: str | None, adresse: str) -> bool:
    """Ob robots.txt das Lesen erlaubt. Ohne robots.txt ist es erlaubt."""
    if not robots:
        return True
    regeln = RobotFileParser()
    regeln.parse(robots.splitlines())
    return regeln.can_fetch(NAME, adresse)


async def _hole(kunde: httpx.AsyncClient, adresse: str) -> httpx.Response | None:
    """Holt eine Adresse und folgt wenigen Weiterleitungen; jede Station muss öffentlich sein."""
    for _ in range(WEITERLEITUNGEN + 1):
        if not await asyncio.to_thread(oeffentlich, adresse):
            return None
        antwort = await kunde.get(adresse)
        if antwort.status_code in (301, 302, 303, 307, 308) and antwort.headers.get("location"):
            adresse = urljoin(adresse, antwort.headers["location"])
            continue
        return antwort
    return None


async def lies(adresse: str) -> str | None:
    """Der Text einer Seite, oder None, wenn sie sich nicht lesen lässt oder das Lesen nicht erlaubt ist."""
    teile = urlsplit(adresse)
    try:
        async with httpx.AsyncClient(headers=KOPF, timeout=FRIST_SEKUNDEN, follow_redirects=False) as kunde:
            robots = await _hole(kunde, f"{teile.scheme}://{teile.netloc}/robots.txt")
            if robots is not None and robots.status_code in (401, 403):
                return None                               # die Seite will keine Programme
            if not erlaubt_laut_robots(robots.text if robots is not None and robots.status_code == 200 else None, adresse):
                return None
            antwort = await _hole(kunde, adresse)
    except (httpx.HTTPError, ValueError):
        return None
    if antwort is None or antwort.status_code != 200 or len(antwort.content) > HOECHSTENS_BYTES:
        return None
    if not antwort.headers.get("content-type", "text/html").startswith(("text/", "application/xhtml")):
        return None
    return als_text(antwort.text)
