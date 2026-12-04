"""Im gespeicherten Postfach suchen und eine Mail im Wortlaut lesen, für das Gespräch.

Gespeichert sind die Mails der letzten 30 Tage mit Absender, Betreff und einer kurzen Zusammenfassung (ablage.py). Hier
wird darin gesucht: nach Absender oder Empfänger, nach Wörtern, nach Zeitraum. Der Text einer Mail liegt nicht bei
uns; er kommt beim Lesen frisch aus dem Postfach und wird nicht gespeichert. Sichtbar nur für die Person selbst.
"""

import asyncio
from uuid import UUID

from server.anbieter import tuer as anbieter
from server.kern.tuer import firmen_verbindung
from server.anbindungen import tuer as anbindungen
from server.post import ablage, entwuerfe, faecher, gmailfach

HOECHSTENS = 15
MAX_TAGE = ablage.BEHALTE_TAGE
TEXT_ZEICHEN = 4000


def _muster(wort: str) -> str:
    return "%" + wort.strip().replace("\\", "").replace("%", "").replace("_", " ") + "%"


def suche(konto: dict, worte: str = "", wer: str = "", tage: int = MAX_TAGE, ordner: str = "", hoechstens: int = HOECHSTENS) -> list[dict]:
    """Mails aus den letzten Tagen, die neueste zuerst. wer: Name oder Adresse des Absenders (bei gesendeten: des Empfängers).
    worte: was in Betreff oder Zusammenfassung stehen soll (jedes Wort muss vorkommen). ordner: eingang, gesendet oder beides."""
    bedingungen, werte = ["konto_id = %s", "zeit > now() - make_interval(days => %s)"], [konto["id"], max(1, min(int(tage), MAX_TAGE))]
    if ordner in ("eingang", "gesendet"):
        bedingungen.append("ordner = %s")
        werte.append(ordner)
    for teil in wer.split()[:4]:
        bedingungen.append("(von_name ILIKE %s OR von_email ILIKE %s OR (ordner = 'gesendet' AND an::text ILIKE %s))")
        werte += [_muster(teil)] * 3
    for wort in worte.split()[:6]:
        bedingungen.append("(betreff ILIKE %s OR zusammenfassung ILIKE %s OR von_name ILIKE %s)")
        werte += [_muster(wort)] * 3
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        mails = verbindung.execute(
            "SELECT id, ordner, betreff, von_name, von_email, an, zeit, zusammenfassung, art, antwort_offen, anhaenge, verbindung_id FROM post_mails "
            f"WHERE {' AND '.join(bedingungen)} ORDER BY zeit DESC LIMIT %s", (*werte, max(1, min(hoechstens, 40)))).fetchall()
    return faecher.beschrifte(konto, mails)


def lage(konto: dict) -> list[dict]:
    """Welche Postfächer Obtru liest, ob sie arbeiten und wann sie zuletzt abgerufen wurden. Leer: keines verbunden."""
    return [{"name": faecher.name(fach), "dienst": fach["adapter"], "privat": fach["privat"], "gestoert": fach["status"] == "fehler",
             "fehler": fach["fehler"], "zuletzt_abgerufen_am": fach["zuletzt_abgerufen_am"]} for fach in faecher.alle(konto)]


def ohne_lesen(konto: dict) -> list[str]:
    """Postfächer, die verbunden sind, bei denen die Person das Lesen aber nicht eingeschaltet hat (Gmail). Aus dem Gespräch
    vom 03.12.2026: Obtru sagte „kein Postfach verbunden“, während in den Anbindungen „verbunden“ stand."""
    lesbar = {fach["id"] for fach in faecher.alle(konto)}
    return [faecher.name(fach) for fach in anbindungen.postfaecher(konto) if fach["id"] not in lesbar]


async def lies(konto: dict, mail_id: UUID) -> dict | None:
    """Eine Mail mit ihrem Text, frisch aus dem Postfach. None, wenn es sie nicht (mehr) gibt. Ist der Text gerade nicht zu
    holen, bleibt er leer und die Zusammenfassung muss reichen."""
    mail = await asyncio.to_thread(entwuerfe.bezugsmail, konto, mail_id)
    if mail is None:
        return None
    text = ""
    try:
        if gmailfach.ist(mail["fremd_id"]):
            text = await gmailfach.mail_text(konto, mail["fremd_id"])
        else:
            zugang = await faecher.outlook_zugang(konto, await asyncio.to_thread(faecher.fuer_mail, konto, mail))
            text = await anbieter.microsoft.mail_text(zugang, mail["fremd_id"]) if zugang else ""
    except (anbieter.AnbieterFehler, ValueError):
        text = ""
    return {**mail, "text": text[:TEXT_ZEICHEN]}
