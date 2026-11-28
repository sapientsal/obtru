"""Fragen an Portale aus dem Gespräch heraus.

Der Gesprächskopf sagt „Schaue ich im CRM nach.“, wenn er nach Daten aus
einem verbundenen Portal gefragt wird. Daran erkennt Obtru den Auftrag,
fragt im Hintergrund und spricht die Antwort, sobald sie da ist.
"""

import re
from collections.abc import Callable

from server.portale import ablauf

MUSTER = re.compile(r"^\W*schaue? ich (?:im|in|bei) (?P<name>[\w .-]{2,40}?) nach\b", re.IGNORECASE)
NAMEN = {"crm": ("crm",), "accountable": ("accountable", "buchhaltung"), "hubspot": ("hubspot",)}


def als_text(konto: dict) -> str:
    """Für das Wissen des Gesprächskopfs: welche Portale verbunden sind und wie er sie nutzt."""
    portale = ablauf.verbunden(konto)
    if not portale:
        return ""
    namen = " und ".join(portal.name for portal in portale)
    beispiel = portale[0].name
    return (f"Portale: Verbunden sind {namen}. Fragt die Person nach Zahlen oder Daten, die dort stehen, beginne deine Antwort "
            f"genau mit „Schaue ich im {beispiel} nach.“ (mit dem passenden Namen) und sag danach nur noch, dass es einen Moment "
            "dauert. Nenne keine Zahl, die Antwort kommt gleich von selbst. Die Antworten aus den Portalen stehen danach auch unter Heute.")


def portal_aus(antwort: str, verbunden: list) -> ablauf.Portal | None:
    treffer = MUSTER.match(antwort)
    if not treffer:
        return None
    name = treffer.group("name").lower()
    for portal in verbunden:
        if any(wort in name for wort in NAMEN.get(portal.id, (portal.id,))):
            return portal
    return verbunden[0] if len(verbunden) == 1 else None


def aus_gespraech(konto: dict, frage: str, antwort: str, vorher: list[str], sprich: Callable[[str], None]) -> bool:
    """Startet die Frage im Portal, wenn der Gesprächskopf angekündigt hat nachzuschauen. Muss in laufender Server-Arbeit gerufen werden."""
    if not frage.strip():
        return False
    portal = portal_aus(antwort, ablauf.verbunden(konto))
    if portal is None:
        return False
    zusammenhang = " / ".join(text for text in vorher[-2:] if text.strip())
    auftrag = f"{frage.strip()} (Davor im Gespräch: {zusammenhang})" if zusammenhang else frage.strip()

    def danach(anfrage: dict) -> None:
        if anfrage["status"] == "fertig":
            sprich(f"Antwort aus {portal.name} auf die Frage „{frage.strip()}“: {anfrage['antwort']} Sag das jetzt kurz und natürlich, "
                   "mit den Zahlen genau so. Kein Gruß, keine Einleitung.")
        else:
            sprich(f"Im {portal.name} hat das Nachschauen nicht geklappt: {anfrage['fehler']} Sag das kurz.")

    ablauf.frage(konto, portal, auftrag[:600], danach)
    return True
