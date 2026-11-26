"""Das Gedächtnis lesen und ändern.

Wer darf was:
- Persönliche Einträge sieht und ändert nur die Person selbst.
- Firmeneinträge, die gelten, sieht jeder in der Firma. Ändern und löschen darf die Leitung.
- Einen Vorschlag für die Firma kann jeder machen. Er gilt erst, wenn die Leitung zustimmt.
  Den Vorschlag sehen die Leitung und wer ihn gemacht hat.
- Was die Leitung ausdrücklich sagt, im Kennenlernen erzählt oder selbst schreibt, gilt für die
  Firma sofort. Nur was nebenbei herausgehört wurde, bleibt auch bei ihr ein Vorschlag.
"""

from uuid import UUID

from server.gedaechtnis.arten import ARTEN, HERKUNFT, LEITUNG, gueltig
from server.kern.tuer import firmen_verbindung

SPALTEN = "id, bereich, art, text, begruendung, herkunft, status, konto_id, von_konto_id, erstellt_am, geaendert_am"
MAX_EINTRAEGE_JE_PERSON = 200
MAX_ZEICHEN = 600
GILT_SOFORT_BEI_LEITUNG = ("gesagt", "kennenlernen", "uebernommen", "getippt")


def ist_leitung(konto: dict) -> bool:
    return konto["rolle"] in LEITUNG


def liste(konto: dict) -> dict[str, list[dict]]:
    """Alles, was dieses Konto sehen darf, getrennt nach ich, firma und vorschlaege."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeilen = verbindung.execute(
            f"SELECT g.{SPALTEN.replace(', ', ', g.')}, k.name AS von_name FROM gedaechtnis g "
            "LEFT JOIN konten k ON k.id = g.von_konto_id "
            "WHERE g.konto_id = %s OR g.bereich = 'firma' ORDER BY g.erstellt_am",
            (konto["id"],),
        ).fetchall()
    ergebnis: dict[str, list[dict]] = {"ich": [], "firma": [], "vorschlaege": []}
    for zeile in zeilen:
        if zeile["bereich"] == "ich":
            ergebnis["ich"].append(zeile)
        elif zeile["status"] == "gilt":
            ergebnis["firma"].append(zeile)
        elif ist_leitung(konto) or zeile["von_konto_id"] == konto["id"]:
            ergebnis["vorschlaege"].append(zeile)
    return ergebnis


def lege_an(konto: dict, bereich: str, art: str, text: str, herkunft: str, begruendung: str = "") -> UUID | None:
    """Legt einen Eintrag an. Persönliches gilt sofort. Firmenwissen ist zuerst ein Vorschlag,
    außer die Leitung hat es ausdrücklich gesagt oder selbst geschrieben."""
    text = text.strip()
    if not gueltig(bereich, art) or herkunft not in HERKUNFT:
        raise ValueError(f"Unbekannte Art oder Herkunft: {bereich}/{art}/{herkunft}")
    if not text or len(text) > MAX_ZEICHEN:
        raise ValueError(f"Ein Eintrag braucht 1 bis {MAX_ZEICHEN} Zeichen")
    ich = bereich == "ich"
    gilt = ich or (ist_leitung(konto) and herkunft in GILT_SOFORT_BEI_LEITUNG)
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        anzahl = verbindung.execute(
            "SELECT count(*) AS n FROM gedaechtnis WHERE konto_id = %s OR von_konto_id = %s",
            (konto["id"], konto["id"])).fetchone()["n"]
        if anzahl >= MAX_EINTRAEGE_JE_PERSON:
            return None
        return verbindung.execute(
            "INSERT INTO gedaechtnis (firma_id, konto_id, von_konto_id, bereich, art, text, begruendung, herkunft, status) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
            (konto["firma_id"], konto["id"] if ich else None, konto["id"], bereich, art, text,
             begruendung.strip()[:400], herkunft, "gilt" if gilt else "vorschlag"),
        ).fetchone()["id"]


def darf_aendern(konto: dict, zeile: dict) -> bool:
    if zeile["bereich"] == "ich":
        return zeile["konto_id"] == konto["id"]
    return ist_leitung(konto) or (zeile["status"] == "vorschlag" and zeile["von_konto_id"] == konto["id"])


def _hole(verbindung, eintrag_id: UUID) -> dict | None:
    return verbindung.execute(f"SELECT {SPALTEN} FROM gedaechtnis WHERE id = %s FOR UPDATE", (eintrag_id,)).fetchone()


def aendere(konto: dict, eintrag_id: UUID, text: str) -> bool:
    text = text.strip()
    if not text or len(text) > MAX_ZEICHEN:
        raise ValueError(f"Ein Eintrag braucht 1 bis {MAX_ZEICHEN} Zeichen")
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = _hole(verbindung, eintrag_id)
        if zeile is None or not darf_aendern(konto, zeile):
            return False
        verbindung.execute("UPDATE gedaechtnis SET text = %s, geaendert_am = now() WHERE id = %s", (text, eintrag_id))
    return True


def loesche(konto: dict, eintrag_id: UUID) -> bool:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = _hole(verbindung, eintrag_id)
        if zeile is None or not darf_aendern(konto, zeile):
            return False
        verbindung.execute("DELETE FROM gedaechtnis WHERE id = %s", (eintrag_id,))
    return True


def entscheide(konto: dict, eintrag_id: UUID, ja: bool) -> dict | None:
    """Die Leitung macht einen Vorschlag zur Regel oder verwirft ihn."""
    if not ist_leitung(konto):
        return None
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeile = _hole(verbindung, eintrag_id)
        if zeile is None or zeile["status"] != "vorschlag":
            return None
        if ja:
            verbindung.execute("UPDATE gedaechtnis SET status = 'gilt', geaendert_am = now() WHERE id = %s", (eintrag_id,))
        else:
            verbindung.execute("DELETE FROM gedaechtnis WHERE id = %s", (eintrag_id,))
    return zeile


def als_text(konto: dict) -> str:
    """Das Gedächtnis als Text für den Gesprächskopf: Persönliches und geltende Firmenregeln."""
    eintraege = liste(konto)
    teile: list[str] = []
    for bereich, zeilen, titel in (("ich", eintraege["ich"], "Über die Person"), ("firma", eintraege["firma"], "Über die Firma")):
        for art, ueberschrift in ARTEN[bereich].items():
            passend = [zeile["text"] for zeile in zeilen if zeile["art"] == art]
            if passend:
                teile.append(f"{titel}, {ueberschrift}:\n" + "\n".join(f"- {text}" for text in passend))
    return "\n\n".join(teile)
