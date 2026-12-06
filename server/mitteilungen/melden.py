"""Eine Mitteilung melden: prüfen, ob sie jetzt aufs Gerät darf, festhalten und an alle Geräte der Person schicken.

Bereiche melden nur Ereignisse einer der vier Arten; welche Branche dahintersteht, spielt hier keine Rolle.
Die Regeln sitzen im Programm: ausgeschaltete Arten und die Ruhezeit bleiben still, mehr als
HOECHSTENS_JE_STUNDE in einer Stunde wird gedrosselt, und dasselbe Ereignis (schluessel) kommt nie zweimal.
Eine Mitteilung enthält nur einen kurzen Hinweis, keine Inhalte von Mails.
"""

import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from server.anbieter import tuer as anbieter
from server.kern.tuer import protokolliere
from server.mitteilungen import ablage, schluessel

ORT = ZoneInfo("Europe/Berlin")
HOECHSTENS_JE_STUNDE = 6
log = logging.getLogger(__name__)


def ist_ruhezeit(stunde: int, ab: int, bis: int) -> bool:
    if ab == bis:
        return False
    return ab <= stunde or stunde < bis if ab > bis else ab <= stunde < bis


def entscheide(konto: dict, art: str, jetzt: datetime) -> str:
    """Was mit einer Mitteilung geschieht: gesendet, still, gedrosselt oder ohne_geraet."""
    if art == "probe":
        return "gesendet" if ablage.abos(konto) else "ohne_geraet"
    wahl = ablage.einstellungen(konto)
    if art in wahl["aus"] or ist_ruhezeit(jetzt.hour, wahl["ruhe_ab"], wahl["ruhe_bis"]):
        return "still"
    if ablage.gesendet_seit(konto, 60) >= HOECHSTENS_JE_STUNDE:
        return "gedrosselt"
    return "gesendet" if ablage.abos(konto) else "ohne_geraet"


def melde(konto: dict, art: str, titel: str, text: str = "", ziel: str = "heute", kennung: str = "", jetzt: datetime | None = None) -> str:
    """Meldet ein Ereignis. Gibt zurück, was geschah; wirft nie (eine Mitteilung darf keinen Lauf stören)."""
    try:
        jetzt = jetzt or datetime.now(ORT)
        kennung = kennung or f"{art}:{titel}:{jetzt:%Y-%m-%d %H:%M}"
        status = entscheide(konto, art, jetzt)
        if not ablage.halte_fest(konto, art, titel, text, ziel, kennung, status):
            return "schon_gemeldet"
        if status == "gesendet":
            _schicke(konto, {"titel": titel, "text": text, "ziel": ziel, "art": art})
        protokolliere(konto["firma_id"], "mitteilungen", "gemeldet", konto["id"], einzelheiten={"art": art, "status": status})
        return status
    except Exception:
        log.exception("Mitteilung ließ sich nicht melden")
        return "fehler"


def _schicke(konto: dict, nachricht: dict) -> None:
    pem, _ = schluessel.paar()
    for abo in ablage.abos(konto):
        try:
            anbieter.webpush.sende(abo, nachricht, pem, schluessel.kontakt())
            ablage.abo_erreicht(konto, abo["id"])
        except anbieter.webpush.AboWeg:
            ablage.abo_weg(konto, abo["id"])
        except anbieter.AnbieterFehler as fehler:
            log.warning("Mitteilung an ein Gerät ging nicht raus: %s", fehler)
