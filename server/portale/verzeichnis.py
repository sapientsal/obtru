"""Welche Portale Obtru kennt und was an jedem besonders ist (Login-Seite, Startseite, Seiten, die es immer liest)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Portal:
    id: str
    adapter: str
    name: str
    beispiel: str        # eine Beispiel-Adresse für die Login-Seite, nur als Hilfe beim Eintragen
    vorschlag: str = ""  # die Login-Seite, wenn sie für alle gleich ist: schon eingetragen
    start: str = ""      # wo Obtru nach dem Login beginnt, wenn die Seite direkt danach nicht taugt (etwa ein Einmal-Link)
    vorlagen: tuple[str, ...] = ()   # Seiten, die Obtru beim Kennenlernen immer liest; {nr} ist die Kontonummer


PORTALE = {
    "accountable": Portal("accountable", "portal_accountable", "Accountable", "https://…accountable…/login"),
    "crm": Portal("crm", "portal_crm", "CRM", "https://crm.eure-firma.de/login"),
    "hubspot": Portal("hubspot", "portal_hubspot", "HubSpot", "https://app.hubspot.com/login", "https://app.hubspot.com/login",
                      "https://app.hubspot.com/", ("https://app.hubspot.com/contacts/{nr}/objects/0-3/views/all/list",
                                                   "https://app.hubspot.com/contacts/{nr}/objects/0-1/views/all/list")),
}
