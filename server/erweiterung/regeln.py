"""Was Obtru auf einer Website allein tun darf und wofür er das Ja der Person braucht (Entscheidung 043, Scheibe 4).

Das entscheidet dieses Programm, nicht die KI. Ansehen (Link, aufklappen, blättern) und Felder ausfüllen geht ohne Ja:
Es ist sichtbar und noch nichts ist abgeschickt. Auch eine Suche abschicken ist Ansehen. Alles andere, was etwas abschickt oder verändert, braucht ein Ja. Hat die
Person eine Website auf „allein“ gestellt, entfällt das Ja dort für Unverfängliches (suchen, filtern, weiter); für
Heikles (kaufen, bezahlen, senden, löschen, veröffentlichen …) bleibt es immer.
"""

import re

MODI = ("fragen", "allein")
HEIKEL = re.compile(
    r"kauf|bestell|buchen|buchung|reservier|bezahl|zahlungspflichtig|kasse|checkout|buy|order|pay|purchase|book|überweis|transfer|"
    r"lösch|delete|entfern|remove|kündig|stornier|cancel|send|abschick|absend|submit|einreich|veröffentlich|publish|posten|\bpost\b|teilen|share|"
    r"abmeld|log ?out|sign ?out|anmeld|log ?in|sign ?in|registrier|sign ?up|konto erstellen|abonnier|subscribe|zustimm|akzeptier|accept|agree|"
    r"einlad|invite|unterschreib|\bsign\b|anfrag|nachricht|bewerb|antwort|reply|kommentier|comment|bewert|review|speicher|save|"
    r"ändern|change|update|hochlad|upload|bestätig|confirm|anforder|beantrag|request|verlänger|upgrade|freischalt|aktivier|deaktivier|"
    r"einlös|übernehm|weiterleit|forward|export|import|zurücksetz|reset", re.IGNORECASE)


def heikel(text: str) -> bool:
    """Ob eine Beschriftung nach etwas klingt, das nach außen geht oder sich schwer zurücknehmen lässt."""
    return bool(HEIKEL.search(text))


def braucht_ja(auftrag: dict, stelle: dict | None, modus: str) -> bool:
    """Ob dieser Schritt erst nach dem Ja der Person laufen darf. auftrag: was an die Erweiterung ginge; stelle: worauf."""
    if auftrag["art"] in ("gehe", "blaettere", "zurueck") or stelle is None:
        return False
    if stelle["art"] == "aktion":
        # Seit dem 03.12.2026: Eine Stelle außerhalb eines Formulars, deren Beschriftung nicht heikel klingt (eine Buchung
        # öffnen, „Details“, „Zahlungsbeleg drucken“), ist Ansehen und braucht kein Ja. Was in einem Formular sitzt oder
        # heikel klingt, braucht es weiter. Meldet eine ältere Erweiterung „sendet“ nicht, gilt die Stelle als sendend.
        if heikel(stelle["text"]):
            return True
        return modus != "allein" and stelle.get("sendet", True) and not stelle.get("suche")
    if stelle["art"] == "feld" and auftrag.get("absenden"):
        # Seit dem 04.12.2026: Eine Suche abschicken ist Ansehen (aus dem Gespräch vom 03.12.: drei Ja-Fragen, nur um in den
        # eigenen Mails zu suchen). Jedes andere Feld schickt etwas ab und braucht das Ja.
        return not stelle.get("suche") or heikel(stelle["text"])
    return False                                      # Link, Aufklapper, Feld ausfüllen ohne Absenden


def frage_zum_ja(auftrag: dict, stelle: dict, ausgefuellt: dict[str, str]) -> str:
    """Der Satz, mit dem Obtru um das Ja bittet: was er tun will und was er dafür ausgefüllt hat."""
    was = (f"„{auftrag['wert']}“ in „{stelle['text']}“ eintragen und abschicken" if stelle["art"] == "feld"
           else f"auf „{stelle['text']}“ klicken")
    felder = "; ".join(f"{name}: {wert}" for name, wert in list(ausgefuellt.items())[-8:])
    return f"Soll ich {was}?" + (f" Ausgefüllt habe ich: {felder}." if felder else "")


def darf_springen(adresse: str, unterseiten: list[dict]) -> bool:
    """Ob Obtru direkt zu dieser Adresse springen darf: nur, wenn er für die Person schon einmal genau auf dieser Seite war.
    Die Liste kommt aus der eigenen Ablage (erfahrung.py), nie von einer Website."""
    return any(seite["adresse"].rstrip("/") == adresse.rstrip("/") for seite in unterseiten)


def darf_oeffnen(bereich: str, gesagt: str) -> bool:
    """Ob Obtru mitten in einer Aufgabe zu dieser Website wechseln darf (Entscheidung 046): nur, wenn die Person sie selbst
    genannt hat, mit Adresse („linkedin.com“) oder mit Namen („LinkedIn“). Eine Website, die nur auf einer Seite steht, nie."""
    teile, worte = bereich.lower().split("."), gesagt.lower()
    kern = teile[-2] if len(teile) >= 2 else ""
    return len(kern) >= 3 and (bereich.lower() in worte or re.search(rf"(?<![a-z0-9äöüß]){re.escape(kern)}(?![a-z0-9äöüß])", worte) is not None)
