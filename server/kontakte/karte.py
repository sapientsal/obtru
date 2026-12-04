"""Eine Karte als Text: für das Gespräch, für Mails an diese Person, für die Seite."""

from zoneinfo import ZoneInfo

from server.kontakte import ablage, quellen

ORT = ZoneInfo("Europe/Berlin")


def als_text(konto: dict, karte: dict | None, name: str = "", mit_bereichen: bool = True) -> str:
    """Was Obtru über jemanden weiß: Karte (nur geltende Fakten, keine Vorschläge) und was die Bereiche live wissen."""
    teile = []
    if karte:
        kopf = karte["name"] + "".join(f" · {t}" for t in (karte["rolle"], karte["gehoert_zu"]) if t)
        teile.append(kopf + (f" — {karte['kurz']}" if karte["kurz"] else ""))
        for f in ablage.fakten(konto, karte["id"]):
            if f["status"] == "gilt":
                teile.append(f"- {ablage.ARTEN[f['art']]}: {f['text']} (seit {f['gilt_seit'].astimezone(ORT):%d.%m.%Y}"
                             + (f", {f['quelle']}" if f["quelle"] else "") + ")")
    for bereich, saetze in (quellen.zu(konto, karte["name"] if karte else name) if mit_bereichen else {}).items():
        teile += [f"- {bereich}: {satz}" for satz in saetze]
    return "\n".join(teile)


def fuer(konto: dict, name: str = "", email: str = "", mit_bereichen: bool = True) -> str:
    """Für Module, die an jemanden schreiben: die Karte zu Name oder Adresse als Text, sonst leer.
    mit_bereichen=False, wenn ein Bereich nach seinem eigenen Händler fragt (er kennt seine Daten selbst)."""
    karte = ablage.finde(konto, name, email)
    if karte is None and not mit_bereichen:
        return ""
    return als_text(konto, karte, name, mit_bereichen)
