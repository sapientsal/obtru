"""Die Schritte, die Pläne aus dem Gespräch bei den Angeboten verwenden dürfen. Senden ist nicht dabei."""

import asyncio

from server.angebote import abholen, anpassen, entwerfen, haendler, senden

GRUENDE = {"kein_gmail": "Gmail ist nicht verbunden", "kein_absender": "Es ist nicht eingetragen, von wem die Listen kommen",
           "nicht_eingestellt": "Es ist nicht eingetragen, in welcher Ansicht die Händler stehen",
           "nicht_verbunden": "HubSpot ist nicht verbunden"}


def _entwurf(konto: dict, name: str) -> dict:
    mail = anpassen.finde(senden.liste(konto, ("entwurf", "fehler")), name)
    if mail is None:
        raise ValueError(f"Zu „{name}“ finde ich keinen eindeutigen Entwurf")
    return mail


async def listen_holen(konto: dict, angaben: dict, umgebung: dict) -> str:
    ergebnis = await abholen.hole_ab(konto, sichtbar=True)
    if ergebnis["status"] in GRUENDE or ergebnis["status"] == "fehler":
        raise ValueError(GRUENDE.get(ergebnis["status"], ergebnis.get("fehler", "Gmail hat nicht geantwortet")))
    await entwerfen.erstelle(konto, wuensche_jetzt=umgebung["gesagt"])
    mails = await asyncio.to_thread(senden.zahl, konto)
    return f"{ergebnis.get('neu', 0)} neue Listen, {mails['entwuerfe']} Mails an Händler liegen bereit"


async def haendler_lesen(konto: dict, angaben: dict, umgebung: dict) -> str:
    ergebnis = await haendler.lies(konto)
    stand = haendler.stand(konto) or {}
    if ergebnis["status"] != "gelesen":
        raise ValueError(GRUENDE.get(ergebnis["status"]) or stand.get("schritt") or "Das Lesen hat nicht geklappt")
    return stand.get("schritt", "Händler gelesen")


async def mails_neu_schreiben(konto: dict, angaben: dict, umgebung: dict) -> str:
    ergebnis = await entwerfen.erstelle(konto, neu_schreiben=True, wuensche_jetzt=umgebung["gesagt"])
    return f"{ergebnis.get('entwuerfe', 0)} Mails neu geschrieben, von Hand geänderte blieben"


async def mail_anpassen(konto: dict, angaben: dict, umgebung: dict) -> str:
    mail = await asyncio.to_thread(_entwurf, konto, angaben.get("haendler", ""))
    await anpassen.passe_an(konto, mail, [angaben.get("wunsch", ""), *umgebung["gesagt"][-2:]])
    return f"Mail an {mail['haendler_name']} angepasst"


async def haendler_weglassen(konto: dict, angaben: dict, umgebung: dict) -> str:
    mail = await asyncio.to_thread(_entwurf, konto, angaben.get("haendler", ""))
    await asyncio.to_thread(senden.verwirf, konto, mail["id"], True)
    return f"Mail an {mail['haendler_name']} verworfen"


async def zum_senden_vorlegen(konto: dict, angaben: dict, umgebung: dict) -> str:
    entwuerfe = await asyncio.to_thread(senden.liste, konto, ("entwurf", "fehler"))
    if not entwuerfe:
        return "Es lag keine Mail zum Senden bereit"
    umgebung["zeige"]({"art": "freigabe", "mails": [str(m["id"]) for m in entwuerfe],
                       "text": f"{len(entwuerfe)} Mails an {len(entwuerfe)} Händler senden?"})
    return f"{len(entwuerfe)} Mails liegen zum Senden bereit, es fehlt nur dein Ja auf dem Bildschirm"


PLANSCHRITTE = [
    ("listen_holen", "neue Angebotslisten aus Gmail holen und die Mails an die Händler vorbereiten", "", listen_holen),
    ("haendler_lesen", "die Händler neu aus HubSpot lesen", "", haendler_lesen),
    ("mails_neu_schreiben", "alle Mails an Händler neu schreiben", "", mails_neu_schreiben),
    ("mail_anpassen", "die Mail an einen Händler ändern", "haendler, wunsch", mail_anpassen),
    ("haendler_weglassen", "einen Händler diesmal weglassen", "haendler", haendler_weglassen),
    ("zum_senden_vorlegen", "die Mails zum Senden hinlegen (das Ja gibt die Person selbst)", "", zum_senden_vorlegen),
]
