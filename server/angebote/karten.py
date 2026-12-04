"""Was die Händler-Angebote zu einem Händler wissen, für seine Karte (Live-Quelle der Karten, Entscheidung 037).

Nichts davon wird auf der Karte gespeichert; es kommt immer frisch aus diesem Bereich.
"""

import re

from server.angebote import ablage, antworten
from server.kern.tuer import firmen_verbindung

ZUSATZ = re.compile(r"\b(gmbh|mbh|ag|kg|ohg|co|&|und|autohaus)\b\.?", re.IGNORECASE)


def _form(name: str) -> str:
    return " ".join(re.sub(r"[^\wäöüß ]", " ", ZUSATZ.sub(" ", name.lower())).split())


def finde(konto: dict, name: str) -> dict | None:
    gesucht = _form(name)
    if not gesucht:
        return None
    treffer = [h for h in ablage.haendler(konto) if gesucht == _form(h["name"]) or (len(gesucht) >= 4 and gesucht in _form(h["name"]))]
    return treffer[0] if len(treffer) == 1 else None


def saetze(konto: dict, name: str) -> list[str]:
    """Suchprofil, Ansprechpartner, letzte Mail und letzte Antwort des Händlers als kurze Sätze."""
    haendler = finde(konto, name)
    if haendler is None:
        return []
    grenzen = [f"bis {haendler['max_km']:,} km".replace(",", ".") if haendler["max_km"] else "",
               f"höchstens {haendler['max_jahre']} Jahre alt" if haendler["max_jahre"] else ""]
    ergebnis = [f"Händler, sucht {', '.join(haendler['marken']) or 'keine bestimmten Marken'}" + "".join(f", {g}" for g in grenzen if g) + "."]
    if haendler.get("ansprechpartner"):
        ergebnis.append(f"Ansprechpartner: {haendler['ansprechpartner']}.")
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        mail = verbindung.execute("SELECT gesendet_am, stueck FROM angebot_mails WHERE konto_id = %s AND haendler_id = %s AND status = 'gesendet' "
                                  "ORDER BY gesendet_am DESC LIMIT 1", (konto["id"], haendler["id"])).fetchone()
    if mail:
        ergebnis.append(f"Letzte Mail mit Listen am {mail['gesendet_am']:%d.%m.%Y} ({mail['stueck']} Fahrzeuge).")
    antwort = next((a for a in antworten.liste(konto) if _form(a["haendler_name"]) == _form(haendler["name"])), None)
    if antwort:
        ergebnis.append(f"Letzte Antwort am {antwort['erhalten_am']:%d.%m.%Y}: {antwort['zusammenfassung'] or antwort['art']}.")
    return ergebnis


def namen(konto: dict) -> list[dict]:
    return [{"name": h["name"], "rolle": "Händler", "emails": list(h["emails"])} for h in ablage.haendler(konto)]
