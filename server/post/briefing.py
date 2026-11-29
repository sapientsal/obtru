"""Der Teil von Mails und Kalender im Briefing: Termine heute, Entwürfe, die auf das Ja warten, unbeantwortete Mails."""

from server.briefing.tuer import Teil
from server.post import ablage, entwuerfe
from server.post.ueberblick import ORT, heute


def _uhr(termin: dict) -> str:
    beginn = termin["beginn"]                    # ohne Zeitzone gespeichert heißt: schon deutsche Zeit
    return "ganztägig" if termin["ganztag"] else f"um {(beginn.astimezone(ORT) if beginn.tzinfo else beginn):%H:%M}"


def briefing(konto: dict) -> Teil | None:
    termine = ablage.termine(konto, heute(), 1)
    offen = [e for e in entwuerfe.liste(konto) if e["status"] == "offen"]
    warten = ablage.warten_auf_mich(konto)
    zeilen = []
    if termine:
        erster = termine[0]
        zeilen.append(f"Heute {'ein Termin' if len(termine) == 1 else f'{len(termine)} Termine'}, "
                      f"{'' if len(termine) == 1 else 'der erste '}{_uhr(erster)}: {erster['titel']}.")
    if offen:
        zeilen.append(f"Die Antwort an {offen[0]['an_name'] or ', '.join(offen[0]['an'])} liegt zum Senden bereit." if len(offen) == 1
                      else f"{len(offen)} Mail-Entwürfe warten auf dein Ja.")
    if warten:
        zeilen.append("1 Mail wartet auf deine Antwort." if len(warten) == 1 else f"{len(warten)} Mails warten auf deine Antwort.")
    if not zeilen:
        return None
    return Teil(zeilen, {
        "termine_heute": [{"titel": t["titel"], "wann": _uhr(t), "ort": t["ort"]} for t in termine[:6]],
        "entwuerfe_warten": [{"an": e["an_name"] or ", ".join(e["an"]), "betreff": e["betreff"]} for e in offen[:6]],
        "mails_warten_auf_antwort": [{"von": m["von_name"] or m["von_email"], "worum": m["zusammenfassung"] or m["betreff"]} for m in warten[:6]],
    })
