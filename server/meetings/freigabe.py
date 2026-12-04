"""Die Freigabe eines Meetings: Erst jetzt wird aus den Punkten etwas, das gilt.

Aufgaben und Zusagen wandern in die Aufgaben, Entscheidungen und Vorschläge
ins Firmengedächtnis. Wer was darf, entscheiden diese beiden Module selbst.
"""

from uuid import UUID

from server.aufgaben import tuer as aufgaben
from server.gedaechtnis import tuer as gedaechtnis
from server.meetings import ablage


def _als_aufgabe(konto: dict, punkt: dict, herkunft: str = "meeting") -> bool:
    fuer, name = punkt["fuer_konto_id"], punkt["fuer_name"]
    if fuer is not None and fuer != konto["id"]:
        try:
            return aufgaben.lege_an(konto, punkt["text"][:300], fuer, punkt["faellig_am"], punkt["art"], herkunft) is not None
        except ValueError:          # Aufgaben für andere vergibt nur die Leitung: Dann bleibt sie bei mir, mit Namen.
            fuer, name = None, punkt["person"] or ""
    titel = f"{name}: {punkt['text']}" if name else punkt["text"]
    return aufgaben.lege_an(konto, titel[:300], None, punkt["faellig_am"], punkt["art"], herkunft) is not None


def gib_frei(konto: dict, meeting_id: UUID) -> dict[str, int] | None:
    """Gibt ein bereitliegendes Meeting frei. Gibt None zurück, wenn es keines gibt oder es schon freigegeben ist."""
    if not ablage.setze_status(konto, meeting_id, "freigegeben", nur_von="bereit"):
        return None
    zaehler = {"aufgaben": 0, "zusagen": 0, "entscheidungen": 0, "vorschlaege": 0, "uebersprungen": 0}
    meeting = ablage.hole(konto, meeting_id)
    herkunft = "anruf" if meeting["art"] == "anruf" else "meeting"          # so bleibt zählbar, was aus Anrufen folgt
    for punkt in meeting["punkte"]:
        try:
            if punkt["art"] in ("aufgabe", "zusage"):
                ok, feld = _als_aufgabe(konto, punkt, herkunft), "aufgaben" if punkt["art"] == "aufgabe" else "zusagen"
            elif punkt["art"] == "entscheidung":
                ok, feld = gedaechtnis.halte_fuer_firma_fest(konto, "entscheidung", punkt["text"], "meeting", True), "entscheidungen"
            else:
                ok, feld = gedaechtnis.halte_fuer_firma_fest(konto, "regel", punkt["text"], "meeting", False), "vorschlaege"
        except ValueError:
            ok, feld = False, ""
        zaehler[feld if ok else "uebersprungen"] += 1
    return zaehler
