"""Wo Obtru nach Leads suchen darf, und wie viel: Quellenarten mit Ampel, gesperrte Seiten, Stufen (Entscheidung 041).

Das steht im Programm, nicht in der Anweisung an die KI: Ein Suchplan darf nur die Quellenarten von hier verwenden,
und was auf der Sperrliste steht, fliegt aus jedem Plan und wird bei der Suche gesperrt.
Grün: frei nutzbar. Gelb: nur einzeln nachsehen, nie in Massen abrufen. Vorerst nur Deutschland.
"""

import re

LAND = "Deutschland"

# Kürzel: (Ampel, Name für die Person, was dort steht – für den Arbeitskopf)
QUELLENARTEN: dict[str, tuple[str, str, str]] = {
    "firmenwebsites": ("gruen", "Websites der Firmen", "Impressum, Team, Presse, Karriere, Partner-Seiten der Firmen selbst"),
    "presse": ("gruen", "Presse und Lokalnachrichten", "Pressemitteilungen, Lokalzeitungen, Fachpresse der Branche"),
    "gemeinden": ("gruen", "Städte und Gemeinden", "Ratsbeschlüsse, Bekanntmachungen, Markterkundungen, Vorvermarktung, Bauvorhaben"),
    "ausschreibungen": ("gruen", "Öffentliche Ausschreibungen", "TED (EU), oeffentlichevergabe.de, Förderbescheide"),
    "statistik": ("gruen", "Amtliche Zahlen", "Zensus, Breitbandatlas, Destatis: Haushalte, Gebäude, Versorgung je Ort"),
    "stellenanzeigen": ("gelb", "Stellenanzeigen", "Karriere-Seiten der Firmen und die Jobsuche der Arbeitsagentur, nur einzeln"),
    "verbaende": ("gelb", "Verbände und Messen", "Mitglieder- und Ausstellerlisten, nur einzeln"),
    "register": ("gelb", "Handelsregister", "einzelne Firmen nachschlagen: Sitz, Rechtsform, Geschäftsführung"),
}
AMPEL = {"gruen": "frei nutzbar", "gelb": "nur einzeln nachsehen"}

# Rot (041): Netzwerke und alles hinter Anmeldung, Verzeichnisse und Jobbörsen in Massen, Register mit Abrufverbot.
GESPERRT = ("linkedin.com", "xing.com", "facebook.com", "instagram.com", "gelbeseiten.de", "dasoertliche.de", "11880.com",
            "indeed.com", "stepstone.de", "kununu.com", "transparenzregister.de", "insolvenzbekanntmachungen.de", "northdata.de")
_NAMEN = re.compile(r"\b(linkedin|xing|facebook|instagram|gelbe ?seiten|das ?[oö]rtliche|11880|indeed|stepstone|kununu|"
                    r"transparenzregister|insolvenz\w*|northdata)\b", re.IGNORECASE)

# Was eine Lead-Karte enthalten kann. Die ersten drei gehören immer dazu.
PFLICHTFELDER = {"firma": "Firma", "warum_jetzt": "Warum jetzt", "quelle": "Quelle mit Datum", "ort": "Ort",
                 "ansprechperson": "Zuständige Person", "rolle": "Rolle und Abteilung", "telefon": "Telefon", "email": "E-Mail",
                 "gespraechseinstieg": "Gesprächseinstieg"}
IMMER = ("firma", "warum_jetzt", "quelle")

# Wie viel eine Stufe sucht und liest. cent: grobe Schätzung der Kosten je Auftrag (von, bis). Bisher ein echter Lauf gemessen
# (30.11.2026, schnell, 3 Stellen: 0,66 Dollar); die Spanne bleibt eine Schätzung.
STUFEN = {
    "schnell": {"name": "Schnell", "sucher": 3, "suchen_je_sucher": 4, "lesen_je_sucher": 10, "lueckenrunden": 0, "cent": (50, 150),
                "kurz": "Ein grober Überblick in wenigen Minuten."},
    "gruendlich": {"name": "Gründlich", "sucher": 5, "suchen_je_sucher": 8, "lesen_je_sucher": 16, "lueckenrunden": 2, "cent": (200, 500),
                   "kurz": "Mehr Quellen, zwei Runden „Was fehlt noch?“, jede Angabe doppelt geprüft."},
}
ANFRAGEN_JE_SUCHER = 4
ZEITFENSTER_TAGE = (7, 365)
ZEITFENSTER_UEBLICH = 90


def gesperrt(text: str) -> str:
    """Nennt die gesperrte Quelle, die in einem Text vorkommt (etwa in einer Suchanfrage), sonst ''."""
    klein = text.lower()
    for bereich in GESPERRT:
        if bereich in klein:
            return bereich
    treffer = _NAMEN.search(text)
    return treffer.group(0) if treffer else ""


def kosten_text(stufe: str) -> str:
    """Etwa „geschätzt 1 bis 3 Euro“."""
    von, bis = STUFEN[stufe]["cent"]
    def geld(cent: int) -> str:
        return f"{cent // 100},{cent % 100:02d}".removesuffix(",00")
    if bis < 100:
        return f"geschätzt {von} bis {bis} Cent"
    return f"geschätzt {geld(von)} bis {geld(bis)} Euro"


def als_liste() -> str:
    """Die erlaubten Quellenarten für den Arbeitskopf."""
    return "\n".join(f"- {kurz}: {name} ({AMPEL[ampel]}). {was}" for kurz, (ampel, name, was) in QUELLENARTEN.items())


def uebersicht() -> dict:
    """Für die App: Quellenarten, Felder und Stufen mit geschätzten Kosten."""
    return {"quellenarten": {kurz: {"ampel": ampel, "name": name} for kurz, (ampel, name, _) in QUELLENARTEN.items()},
            "felder": PFLICHTFELDER,
            "stufen": {kurz: {"name": s["name"], "kurz": s["kurz"], "kosten": kosten_text(kurz)} for kurz, s in STUFEN.items()}}
