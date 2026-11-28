"""Angebotslisten aufnehmen: aus Gmail-Anhängen des Lieferanten oder hochgeladen.

Aus Gmail liest Obtru nur Mails des eingestellten Absenders und nur Anhänge,
die nach einer Liste aussehen (Excel, CSV). Die Mails bleiben ungelesen.
"""

import asyncio
from datetime import date, timedelta

from server.anbieter import tuer as anbieter
from server.anbindungen import tuer as anbindungen
from server.angebote import ablage, entwerfen, lesen, zuordnen
from server.kern.tuer import protokolliere

ENDUNGEN = (".xlsx", ".xls", ".csv")
TYPEN = {".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", ".xls": "application/vnd.ms-excel",
         ".csv": "text/csv"}
ERSTES_MAL_TAGE = 14
HOECHSTENS_BYTES = 15 * 1024 * 1024
_laeuft: set = set()


def typ_von(name: str) -> str:
    return next((typ for endung, typ in TYPEN.items() if name.lower().endswith(endung)), "application/octet-stream")


def nimm_auf(konto: dict, name: str, daten: bytes, quelle: str, mail_kennung: str = "", mail_betreff: str = "", eingegangen_am=None):
    """Liest die Liste und speichert sie, auch wenn sie sich nicht lesen ließ (dann mit Fehler). Gibt die id oder None zurück."""
    if not daten:
        raise ValueError("Die Datei ist leer")
    if len(daten) > HOECHSTENS_BYTES:
        raise ValueError("Die Datei ist größer als 15 MB")
    try:
        fahrzeuge = lesen.lies(daten, name)
        zusammenfassung, fehler = lesen.fasse_zusammen(fahrzeuge, name), ""
    except ValueError as grund:
        fahrzeuge, zusammenfassung, fehler = [], {"kw": lesen.kalenderwoche(name)}, str(grund)
    nummer = ablage.speichere(konto, name, typ_von(name), daten, quelle, fahrzeuge, zusammenfassung, fehler, mail_kennung or f"upload:{name}",
                              mail_betreff, eingegangen_am)
    if nummer:
        protokolliere(konto["firma_id"], "angebote", "liste_aufgenommen", konto["id"],
                      einzelheiten={"quelle": quelle, "stueck": zusammenfassung.get("stueck"), "fehler": bool(fehler)})
        if not fehler:
            zuordnen.ordne_liste_zu(konto, nummer)          # gleich sehen, welche Händler passen
    return nummer


async def hole_ab(konto: dict) -> dict:
    """Für den Hintergrundlauf und „Jetzt abrufen“: neue Listen aus Gmail holen."""
    if konto["id"] in _laeuft:
        return {"status": "laeuft_schon"}
    zugang = await asyncio.to_thread(anbindungen.gmail_zugang, konto)
    stand = await asyncio.to_thread(ablage.einstellungen, konto)
    if zugang is None:
        return {"status": "kein_gmail"}
    if not stand["listen_von"]:
        return {"status": "kein_absender"}
    _laeuft.add(konto["id"])
    try:
        adresse, passwort = zugang
        seit = (stand["zuletzt_abgerufen_am"].date() - timedelta(days=1)) if stand["zuletzt_abgerufen_am"] else date.today() - timedelta(days=ERSTES_MAL_TAGE)
        try:
            mails = await asyncio.to_thread(anbieter.gmail.mails, adresse, passwort, seit, stand["listen_von"])
        except anbieter.AnbieterFehler as fehler:
            await asyncio.to_thread(anbindungen.melde_verbindung, konto, "gmail", str(fehler))
            return {"status": "fehler", "fehler": str(fehler)}
        neu = 0
        for mail in mails:
            kennung = mail["message_id"] or f"uid:{mail['uid']}"
            for anhang in mail["anhaenge"]:
                if not anhang["name"].lower().endswith(ENDUNGEN) or await asyncio.to_thread(ablage.schon_da, konto, kennung, anhang["name"]):
                    continue
                daten = await asyncio.to_thread(anbieter.gmail.anhang, adresse, passwort, mail["uid"], anhang["name"])
                if await asyncio.to_thread(nimm_auf, konto, anhang["name"], daten, "gmail", kennung, mail["betreff"], mail["zeit"]):
                    neu += 1
        await asyncio.to_thread(ablage.setze_einstellungen, konto, None, True)
        if neu:
            await entwerfen.erstelle_still(konto)          # neue Listen: gleich die Entwürfe an die passenden Händler
        await asyncio.to_thread(anbindungen.melde_verbindung, konto, "gmail", "", True)
        return {"status": "abgerufen", "neu": neu, "mails": len(mails)}
    finally:
        _laeuft.discard(konto["id"])
