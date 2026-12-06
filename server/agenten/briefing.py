"""Der Teil der Agenten im Briefing: was sie seit gestern Abend getan haben und was dabei schiefging."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from server.agenten.ablage import laeufe
from server.agenten.lauf import AGENTEN
from server.briefing.tuer import Teil

ORT = ZoneInfo("Europe/Berlin")
SEIT_STUNDE = 18                  # „über Nacht“: seit gestern 18 Uhr


def seit(jetzt: datetime | None = None) -> datetime:
    jetzt = jetzt or datetime.now(ORT)
    return (jetzt - timedelta(days=1)).replace(hour=SEIT_STUNDE, minute=0, second=0, microsecond=0)


def briefing(konto: dict, jetzt: datetime | None = None) -> Teil | None:
    grenze = seit(jetzt)
    neu = [l for l in laeufe(konto) if l["status"] != "laeuft" and l["beendet_am"] and l["beendet_am"] >= grenze]
    fertig = [l for l in neu if l["status"] == "fertig" and l["ergebnis"]]
    fehler = [l for l in neu if l["status"] == "fehler"]
    zeilen = ["Über Nacht: " + "; ".join(f"{AGENTEN[l['agent']][0]} – {l['ergebnis'].rstrip('.')}" for l in fertig[:2]) + "."] if fertig else []
    if fehler:
        zeilen.append(f"{AGENTEN[fehler[0]['agent']][0]} hatte einen Fehler: {fehler[0]['fehler'].rstrip('.')}." if len(fehler) == 1
                      else f"{len(fehler)} Läufe der Agenten sind gescheitert, zuletzt: {fehler[0]['fehler'].rstrip('.')}.")
    if not zeilen:
        return None
    return Teil(zeilen, {
        "erledigt": [{"agent": AGENTEN[l["agent"]][0], "aufgabe": l["aufgabe"], "ergebnis": l["ergebnis"]} for l in fertig[:8]],
        "fehler": [{"agent": AGENTEN[l["agent"]][0], "aufgabe": l["aufgabe"], "fehler": l["fehler"]} for l in fehler[:5]],
    })
