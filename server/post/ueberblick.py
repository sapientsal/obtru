"""Was aus Mails und Kalender für das Mitdenken, das Gespräch und die Seite Heute wichtig ist."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

from server.post import ablage, vorgaenge

ORT = ZoneInfo("Europe/Berlin")


def heute() -> date:
    return datetime.now(ORT).date()


def _termin(termin: dict) -> dict:
    return {"titel": termin["titel"], "beginn": termin["beginn"].isoformat(timespec="minutes"), "ende": termin["ende"].isoformat(timespec="minutes"),
            "ganztag": termin["ganztag"], "ort": termin["ort"], "online": termin["online"], "teilnehmer": termin["teilnehmer"][:8]}


def _mail(mail: dict, gegenueber: str) -> dict:
    return {"id": str(mail["id"]), gegenueber: (mail["von_name"] or mail["von_email"]) if gegenueber == "von" else ", ".join(mail["an"][:3]),
            "betreff": mail["betreff"], "worum": mail["zusammenfassung"], "am": mail["zeit"].astimezone(ORT).date().isoformat(),
            "anhaenge": [{"name": a["name"], "typ": a["typ"], "groesse": a["groesse"]} for a in mail.get("anhaenge") or []]}


def fuer(konto: dict, tage: int = 7) -> dict:
    """Termine der nächsten Tage, offene Antworten in beide Richtungen und die Vorgänge, die Obtru im Blick behält."""
    im_blick = {vorgang["faden"] for vorgang in vorgaenge.laufende(konto) if vorgang["faden"]}
    return {
        "termine": [_termin(termin) for termin in ablage.termine(konto, heute(), tage)],
        "mails_warten_auf_antwort": [_mail(mail, "von") for mail in ablage.warten_auf_mich(konto)],
        "neu_im_postfach": [{**_mail(mail, "von"), "um": mail["zeit"].astimezone(ORT).strftime("%H:%M"), "art": mail["art"],
                             "antwort_offen": mail["antwort_offen"]} for mail in ablage.neueste(konto, hoechstens=12)],
        "du_wartest_auf_antwort": [{**_mail(mail, "an"), "im_blick": mail["faden"] in im_blick} for mail in ablage.ich_warte_auf(konto)],
        "im_blick": [{"an": v["an_name"], "betreff": v["betreff"], "status": v["status"], "nachgefasst": v["versuche"],
                      "faellig_am": v["faellig_am"].isoformat(), "zuletzt": v["verlauf"][-1]["text"] if v["verlauf"] else ""}
                     for v in vorgaenge.liste(konto)],
    }


def als_text(konto: dict) -> str:
    """Für den Gesprächskopf: Termine von heute und morgen, dazu offene Antworten."""
    blick, tag = fuer(konto, 2), heute()
    teile = []
    if blick["termine"]:
        zeilen = []
        for termin in blick["termine"]:
            wann = "heute" if termin["beginn"][:10] == tag.isoformat() else "morgen"
            uhr = "ganztägig" if termin["ganztag"] else f"{termin['beginn'][11:16]} bis {termin['ende'][11:16]} Uhr"
            zeilen.append(f"- {wann} {uhr}: {termin['titel']}" + (f" ({termin['ort']})" if termin["ort"] else ""))
        teile.append("Termine heute und morgen:\n" + "\n".join(zeilen))
    if (neue := ablage.neueste(konto)):
        zusatz = {"rundschreiben": " (Rundschreiben)", "automatisch": " (automatisch)"}
        teile.append("Neueste Mails im Postfach (letzte 24 Stunden, neueste zuerst):\n" + "\n".join(
            f"- {'heute' if m['zeit'].astimezone(ORT).date() == tag else 'gestern'} {m['zeit'].astimezone(ORT):%H:%M} von {m['von_name'] or m['von_email']}: "
            f"{m['zusammenfassung'] or m['betreff']}{zusatz.get(m['art'], '')}{' – braucht eine Antwort' if m['antwort_offen'] else ''}" for m in neue))
    if blick["mails_warten_auf_antwort"]:
        teile.append("Mails, die auf eine Antwort der Person warten:\n" + "\n".join(
            f"- von {mail['von']} am {mail['am']}: {mail['worum'] or mail['betreff']}" for mail in blick["mails_warten_auf_antwort"][:8]))
    if blick["du_wartest_auf_antwort"]:
        teile.append("Die Person wartet auf Antwort:\n" + "\n".join(
            f"- an {mail['an']} seit {mail['am']}: {mail['worum'] or mail['betreff']}" for mail in blick["du_wartest_auf_antwort"][:8]))
    return "\n\n".join(teile)
