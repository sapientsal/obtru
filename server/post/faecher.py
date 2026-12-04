"""Die Postfächer einer Person: welches zu einer Mail oder einem Entwurf gehört, wie es heißt, wie man hineinkommt (Entscheidung 044).

Eine Person kann mehrere Outlook- und Gmail-Postfächer verbinden. Antworten gehen immer aus dem Postfach hinaus, in dem
die Mail ankam. Eine neue Mail geht aus dem Postfach, das am Entwurf steht, sonst aus dem ersten, das nicht privat ist.
"""

from uuid import UUID

from server.anbindungen import tuer as anbindungen

GMAIL, OUTLOOK = "gmail", "outlook"


def alle(konto: dict) -> list[dict]:
    """Die Postfächer, aus denen Obtru liest und sendet: jedes Outlook, und Gmail dort, wo die Person das Lesen eingeschaltet hat."""
    return [fach for fach in anbindungen.postfaecher(konto) if fach["adapter"] == OUTLOOK or fach["postfach"]]


def name(fach: dict) -> str:
    """Wie ein Postfach für die Person heißt: ihr eigener Name dafür, sonst die Adresse."""
    return fach["bezeichnung"] or fach["email"] or ("Gmail" if fach["adapter"] == GMAIL else "Outlook")


def kuerzel(fach: dict) -> str:
    """Hängt an der Kennung von Mails aus einem weiteren Gmail-Postfach, damit sich die Nummern zweier Postfächer nicht treffen."""
    return f"@{fach['id'].hex[:8]}" if fach["fach"] else ""


def haupt(konto: dict, faecher: list[dict] | None = None) -> dict | None:
    """Das Postfach für neue Mails, wenn nichts anderes gesagt ist: das erste, das nicht privat ist, sonst das erste überhaupt."""
    faecher = alle(konto) if faecher is None else faecher
    return next((fach for fach in faecher if not fach["privat"]), faecher[0] if faecher else None)


def nach_id(konto: dict, verbindung_id: UUID | None, faecher: list[dict] | None = None) -> dict | None:
    faecher = alle(konto) if faecher is None else faecher
    return next((fach for fach in faecher if fach["id"] == verbindung_id), None) if verbindung_id else None


def fuer_mail(konto: dict, mail: dict | None, faecher: list[dict] | None = None) -> dict | None:
    """Das Postfach, in dem eine Mail liegt. Älteres ohne Eintrag gehört zum Hauptpostfach seines Dienstes."""
    if not mail:
        return None
    faecher = alle(konto) if faecher is None else faecher
    dienst = GMAIL if str(mail.get("fremd_id", "")).startswith("gmail:") else OUTLOOK
    return nach_id(konto, mail.get("verbindung_id"), faecher) or next((f for f in faecher if f["adapter"] == dienst and f["fach"] == ""), None)


def fuer_entwurf(konto: dict, entwurf: dict, bezug: dict | None = None) -> dict | None:
    """Aus welchem Postfach ein Entwurf hinausgeht: bei einer Antwort aus dem der ursprünglichen Mail, sonst aus dem am Entwurf
    gewählten, sonst aus dem Hauptpostfach."""
    faecher = alle(konto)
    if bezug or entwurf.get("bezug_fremd_id"):
        return fuer_mail(konto, bezug or {"fremd_id": entwurf["bezug_fremd_id"], "verbindung_id": entwurf.get("verbindung_id")}, faecher)
    return nach_id(konto, entwurf.get("verbindung_id"), faecher) or haupt(konto, faecher)


def beschrifte(konto: dict, eintraege: list[dict], faecher: list[dict] | None = None) -> list[dict]:
    """Schreibt an jede Mail (oder jeden Termin), aus welchem Postfach sie stammt und ob es privat ist. Mit nur einem Postfach
    bleibt der Name leer: Dann muss niemand ihn lesen."""
    faecher = alle(konto) if faecher is None else faecher
    for eintrag in eintraege:
        fach = nach_id(konto, eintrag.get("verbindung_id"), faecher)
        eintrag["postfach"] = name(fach) if fach and len(faecher) > 1 else ""
        eintrag["privat"] = bool(fach and fach["privat"])
    return eintraege


async def outlook_zugang(konto: dict, fach: dict | None) -> str | None:
    """Die Zugangsmarke für ein Outlook-Postfach, oder None, wenn es keines ist oder die Anmeldung nicht mehr gilt."""
    return await anbindungen.outlook_zugang(konto, fach["fach"]) if fach and fach["adapter"] == OUTLOOK else None
