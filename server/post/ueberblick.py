"""Was aus Mails und Kalender für das Mitdenken, das Gespräch und die Seite Heute wichtig ist."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

from server.post import ablage, entwuerfe, faecher, vorgaenge

ORT = ZoneInfo("Europe/Berlin")
ENTWUERFE_HOECHSTENS = 4
ENTWURF_ZEICHEN = 700


def heute() -> date:
    return datetime.now(ORT).date()


def _termin(termin: dict) -> dict:
    return {"titel": termin["titel"], "beginn": termin["beginn"].isoformat(timespec="minutes"), "ende": termin["ende"].isoformat(timespec="minutes"),
            "ganztag": termin["ganztag"], "ort": termin["ort"], "online": termin["online"], "teilnehmer": termin["teilnehmer"][:8]}


def _mail(mail: dict, gegenueber: str) -> dict:
    return {"id": str(mail["id"]), gegenueber: (mail["von_name"] or mail["von_email"]) if gegenueber == "von" else ", ".join(mail["an"][:3]),
            "betreff": mail["betreff"], "worum": mail["zusammenfassung"], "am": mail["zeit"].astimezone(ORT).date().isoformat(),
            "anhaenge": [{"name": a["name"], "typ": a["typ"], "groesse": a["groesse"]} for a in mail.get("anhaenge") or []],
            "postfach": mail.get("postfach", ""), "privat": mail.get("privat", False)}      # bei mehreren Postfächern: aus welchem


def fuer(konto: dict, tage: int = 7) -> dict:
    """Termine der nächsten Tage, offene Antworten in beide Richtungen und die Vorgänge, die Obtru im Blick behält.
    Bei mehreren Postfächern steht an jeder Mail, aus welchem sie stammt und ob es privat ist."""
    im_blick = {vorgang["faden"] for vorgang in vorgaenge.laufende(konto) if vorgang["faden"]}
    eigene = faecher.alle(konto)
    beschrifte = lambda eintraege: faecher.beschrifte(konto, eintraege, eigene)   # noqa: E731
    return {
        "termine": [{**_termin(termin), "postfach": termin["postfach"], "privat": termin["privat"]}
                    for termin in beschrifte(ablage.termine(konto, heute(), tage))],
        "mails_warten_auf_antwort": [_mail(mail, "von") for mail in beschrifte(ablage.warten_auf_mich(konto))],
        "neu_im_postfach": [{**_mail(mail, "von"), "um": mail["zeit"].astimezone(ORT).strftime("%H:%M"), "art": mail["art"],
                             "antwort_offen": mail["antwort_offen"]} for mail in beschrifte(ablage.neueste(konto, hoechstens=12))],
        "du_wartest_auf_antwort": [{**_mail(mail, "an"), "im_blick": mail["faden"] in im_blick} for mail in beschrifte(ablage.ich_warte_auf(konto))],
        "im_blick": [{"an": v["an_name"], "betreff": v["betreff"], "status": v["status"], "nachgefasst": v["versuche"],
                      "faellig_am": v["faellig_am"].isoformat(), "zuletzt": v["verlauf"][-1]["text"] if v["verlauf"] else ""}
                     for v in vorgaenge.liste(konto)],
    }


def _aus(eintrag: dict) -> str:
    """Der Zusatz an einer Zeile für den Gesprächskopf, wenn es mehrere Postfächer gibt: aus welchem, und ob privat."""
    return f" [Postfach {eintrag['postfach']}{', privat' if eintrag['privat'] else ''}]" if eintrag.get("postfach") else ""


def als_text(konto: dict) -> str:
    """Für den Gesprächskopf: Termine von heute und morgen, dazu offene Antworten."""
    blick, tag = fuer(konto, 2), heute()
    teile = []
    if blick["termine"]:
        zeilen = []
        for termin in blick["termine"]:
            wann = "heute" if termin["beginn"][:10] == tag.isoformat() else "morgen"
            uhr = "ganztägig" if termin["ganztag"] else f"{termin['beginn'][11:16]} bis {termin['ende'][11:16]} Uhr"
            zeilen.append(f"- {wann} {uhr}: {termin['titel']}" + (f" ({termin['ort']})" if termin["ort"] else "") + _aus(termin))
        teile.append("Termine heute und morgen:\n" + "\n".join(zeilen))
    if (neue := faecher.beschrifte(konto, ablage.neueste(konto))):
        zusatz = {"rundschreiben": " (Rundschreiben)", "automatisch": " (automatisch)"}
        teile.append("Neueste Mails im Postfach (letzte 24 Stunden, neueste zuerst):\n" + "\n".join(
            f"- {'heute' if m['zeit'].astimezone(ORT).date() == tag else 'gestern'} {m['zeit'].astimezone(ORT):%H:%M} von {m['von_name'] or m['von_email']}: "
            f"{m['zusammenfassung'] or m['betreff']}{zusatz.get(m['art'], '')}{' – braucht eine Antwort' if m['antwort_offen'] else ''}{_aus(m)}" for m in neue))
    if blick["mails_warten_auf_antwort"]:
        teile.append("Mails, die auf eine Antwort der Person warten:\n" + "\n".join(
            f"- von {mail['von']} am {mail['am']}: {mail['worum'] or mail['betreff']}{_aus(mail)}" for mail in blick["mails_warten_auf_antwort"][:8]))
    if blick["du_wartest_auf_antwort"]:
        teile.append("Die Person wartet auf Antwort:\n" + "\n".join(
            f"- an {mail['an']} seit {mail['am']}: {mail['worum'] or mail['betreff']}{_aus(mail)}" for mail in blick["du_wartest_auf_antwort"][:8]))
    if (offene := entwuerfe.liste(konto)):
        teile.append(entwuerfe_text(offene))
    return "\n\n".join(teile)


def entwuerfe_text(offene: list[dict]) -> str:
    """Die Mail-Entwürfe, die Obtru geschrieben hat, mit ihrem Text: So weiß Obtru im Gespräch, was drinsteht."""
    zeilen = []
    for entwurf in offene[-ENTWUERFE_HOECHSTENS:]:
        wem = entwurf["an_name"] or ", ".join(entwurf["an"]) or "noch ohne Empfänger"
        if entwurf["status"] == "wird_geschrieben":
            zeilen.append(f"- an {wem}: wird gerade geschrieben. Anlass: {entwurf['anlass']}")
            continue
        lage = "Senden ist gescheitert" if entwurf["status"] == "fehler" else \
            f"geplant, geht am {entwurf['senden_am'].astimezone(ORT):%d.%m. um %H:%M} Uhr von selbst hinaus" if entwurf["senden_am"] else "wartet auf das Ja"
        adresse = "" if entwurf["an"] else " Die Adresse fehlt noch."
        zeilen.append(f"- an {wem}, Betreff „{entwurf['betreff']}“, {lage}.{adresse} Text: {' '.join(entwurf['text'].split())[:ENTWURF_ZEICHEN]}")
    return ("Mail-Entwürfe, die du geschrieben hast (sie liegen unter „Braucht dein Ja“; du kennst ihren Text und kannst sagen, was drinsteht; "
            "ändern, senden oder später senden kann die Person in der Karte; verwerfen kannst du sie auf ihren Wunsch; ein neuer Entwurf an "
            "denselben Empfänger ersetzt den bisherigen):\n" + "\n".join(zeilen))
