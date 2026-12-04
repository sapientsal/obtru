"""Welche Adressen Obtru im Browser der Person öffnen darf: nur https, nur öffentliche Rechner (Entscheidung 043).

Das prüft das Programm, nicht die KI. Aus „porsche.com“ oder „Porsche.de/modelle“ wird eine vollständige Adresse.
"""

import ipaddress
import re
from urllib.parse import urlsplit

_RECHNER = re.compile(r"^(?=.{4,253}$)([a-z0-9äöüß]([a-z0-9äöüß-]{0,61}[a-z0-9äöüß])?\.)+[a-zäöü]{2,24}$")
INTERN = (".local", ".internal", ".lan", ".localhost", ".test", ".invalid", ".example")


def bereinige(roh: str) -> str | None:
    """Macht aus dem Gesagten eine Adresse, die geöffnet werden darf. None, wenn sie nicht erlaubt oder keine Adresse ist."""
    text = roh.strip().lstrip("„“\"'<").rstrip("„“\"'>.,;!? ")
    if not text or " " in text or len(text) > 2000:
        return None
    if "://" not in text:
        if ":" in text:                               # etwa „javascript:…“ oder ein Anschluss: nicht erlaubt
            return None
        text = f"https://{text}"
    try:
        teile = urlsplit(text)
        rechner, anschluss = (teile.hostname or "").lower(), teile.port
    except ValueError:
        return None
    if teile.scheme != "https" or teile.username or teile.password or anschluss not in (None, 443):
        return None
    try:
        ipaddress.ip_address(rechner)
        return None                                   # nackte Nummern-Adressen öffnet Obtru nicht
    except ValueError:
        pass
    if not _RECHNER.match(rechner) or rechner.endswith(INTERN):
        return None
    return f"https://{rechner}{teile.path or '/'}" + (f"?{teile.query}" if teile.query else "")


def bereich(adresse: str) -> str:
    """Der Rechner einer Adresse ohne „www.“, zum Vorlesen und Anzeigen."""
    return (urlsplit(adresse).hostname or "").removeprefix("www.")
