"""Der Teil der Aufgaben im Briefing: Überfälliges, heute Fälliges und Vorschläge, die auf ein Ja warten."""

from server.aufgaben.ablage import heute, liste
from server.briefing.tuer import Teil

NAMEN_HOECHSTENS = 3


def _namen(titel: list[str]) -> str:
    gezeigt = ", ".join(titel[:NAMEN_HOECHSTENS])
    return gezeigt + (f" und {len(titel) - NAMEN_HOECHSTENS} weitere" if len(titel) > NAMEN_HOECHSTENS else "")


def briefing(konto: dict) -> Teil | None:
    tag = heute()
    alle = liste(konto)
    eigene = [a for a in alle if a["status"] == "offen" and a["fuer_konto_id"] == konto["id"] and a["faellig_am"]]
    ueber = [a for a in eigene if a["faellig_am"] < tag]
    faellig = [a for a in eigene if a["faellig_am"] == tag]
    vorschlaege = [a for a in alle if a["status"] == "vorschlag"]
    zeilen = []
    if ueber:
        zeilen.append(f"{'Überfällig ist' if len(ueber) == 1 else f'{len(ueber)} Aufgaben sind überfällig'}: {_namen([a['titel'] for a in ueber])}.")
    if faellig:
        zeilen.append(f"Heute fällig: {_namen([a['titel'] for a in faellig])}.")
    if vorschlaege:
        zeilen.append("1 Vorschlag für eine Aufgabe wartet auf dein Ja." if len(vorschlaege) == 1
                      else f"{len(vorschlaege)} Vorschläge für Aufgaben warten auf dein Ja.")
    if not zeilen:
        return None
    return Teil(zeilen, {
        "ueberfaellig": [{"titel": a["titel"], "art": a["art"], "faellig_am": a["faellig_am"].isoformat()} for a in ueber[:8]],
        "heute_faellig": [{"titel": a["titel"], "art": a["art"]} for a in faellig[:8]],
        "vorschlaege_warten": len(vorschlaege),
    })
