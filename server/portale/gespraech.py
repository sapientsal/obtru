"""Fragen an Portale aus dem Gespräch heraus.

Der Gesprächskopf sagt „Schaue ich im CRM nach.“, wenn er nach Daten aus
einem verbundenen Portal gefragt wird. Daran erkennt Obtru den Auftrag,
fragt im Hintergrund und spricht die Antwort, sobald sie da ist.
"""

import re
from collections.abc import Callable

from server.portale import ablauf

# Der feste Satz ist „Schaue ich im CRM nach.“ Im Gespräch vom 06.12.2026 sagte Obtru „Ich schaue im CRM nach.“ und nichts geschah:
# Beide Wortfolgen gelten, auch mit „sehe“ und einem Wort dazwischen („Ich schaue gleich im CRM nach“).
MUSTER = re.compile(r"^\W*(?:(?:schaue?|sehe?) ich|ich (?:schaue?|sehe))(?: (?:mal|gleich|jetzt|kurz|direkt|sofort)){0,2} (?:im|in|bei) (?P<name>[\w .-]{2,40}?) nach\b", re.IGNORECASE)
NAMEN = {"crm": ("crm",), "accountable": ("accountable", "buchhaltung"), "hubspot": ("hubspot",)}


def als_text(konto: dict) -> str:
    """Für das Wissen des Gesprächskopfs: welche Portale verbunden sind und wie er sie nutzt."""
    portale = ablauf.verbunden(konto)
    if not portale:
        return ""
    namen = " und ".join(portal.name for portal in portale)
    beispiel = portale[0].name
    return (f"Portale: Verbunden sind {namen}. Du bist dort schon angemeldet und kannst selbst nachsehen, ohne die Chrome-Erweiterung: "
            "Zahlen, Listen und Namen, auch in einem Reiter, Menüpunkt oder einer Unterseite (etwa „Recruiting, dann Akquise“). Das Nachsehen "
            "geht von selbst dorthin. Sag deshalb nie, du könnest dort nicht klicken oder bräuchtest die Erweiterung. Du liest dort nur: "
            "Ändern, ausfüllen oder absenden kannst du im Portal nicht. Soll etwas von dort gelesen werden, beginne deine Antwort "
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


def nach_dem_nachsehen(konto: dict, frage: str, vorher: list[str], sage: Callable[[str], None], sprich: Callable[[str], None]) -> Callable[[str], None]:
    """Für die Antwort des gründlichen Kopfs: Kündigt auch er das Nachsehen im Portal an, wird es wirklich gestartet. Gesprochen wird sie in jedem Fall."""
    def sage_und_frage(text: str) -> None:
        aus_gespraech(konto, frage, text, vorher, sprich)
        sage(text)
    return sage_und_frage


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
