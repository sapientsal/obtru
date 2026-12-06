"""Der Teil der Meetings im Briefing: Ergebnisse, die auf die Freigabe warten."""

from server.briefing.tuer import Teil
from server.meetings.ablage import liste


def briefing(konto: dict) -> Teil | None:
    bereit = [m for m in liste(konto) if m["status"] == "bereit"]
    if not bereit:
        return None
    titel = [m["titel"] or "ohne Titel" for m in bereit]
    satz = (f"Das Ergebnis des Meetings „{titel[0]}“ wartet auf deine Freigabe." if len(bereit) == 1
            else f"{len(bereit)} Meeting-Ergebnisse warten auf deine Freigabe.")
    return Teil([satz], {"warten_auf_freigabe": titel[:8]})
