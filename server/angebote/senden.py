"""Mails an Händler ansehen, ändern, verwerfen, freigeben und senden.

Die Freigabe sitzt hier im Programm, nicht in einer Anweisung an die KI:
- Gesendet wird nur eine Mail mit dem Stand „freigegeben“. Den setzt allein
  ein Mensch über freigeben(), mit seiner Kennung und der Zeit.
- Test-Zugänge (Demo-Konten ohne eigenes Passwort) dürfen nicht an echte
  Händler senden.
- Was gesendet ist, geht nie ein zweites Mal raus.
Gesendet wird aus dem verbundenen Gmail, mit der Blindkopie an das CRM und
den Listen im Original als Anhang. Ins Protokoll kommt, dass gesendet wurde,
nicht der Text.
"""

import asyncio
import email.utils
from uuid import UUID

from server.agenten import tuer as agenten
from server.anbieter import tuer as anbieter
from server.anbindungen import tuer as anbindungen
from server.angebote import ablage
from server.gedaechtnis import tuer as gedaechtnis
from server.kern.tuer import firmen_verbindung, protokolliere, system_verbindung

PAUSE_SEKUNDEN = 2.0                 # in ruhigem Tempo, damit Gmail es nicht für Massenpost hält
SPALTEN = ("id, haendler_name, ansprechpartner, an, betreff, text, listen, stueck, status, fehler, bearbeitet, erstellt_am, "
           "freigegeben_am, gesendet_am")
_sendet: set = set()


class NichtErlaubt(Exception):
    """Die Person darf das so nicht. Die Meldung kann man ihr zeigen."""


def halte_alle_an() -> int:
    """Beim Start des Servers: Freigegebene, noch nicht gesendete Mails gehen zurück auf „Entwurf“.

    Ein Sendelauf endet mit jedem Neustart. Danach geht nichts von selbst weiter raus; die Person gibt neu frei.
    Mails, die gerade im Versand hingen, bekommen einen Hinweis, dass sie vielleicht schon draußen sind.
    """
    with system_verbindung() as verbindung:
        zeilen = verbindung.execute(
            "UPDATE angebot_mails SET status = 'entwurf', freigegeben_am = NULL, "
            "fehler = CASE WHEN fehler = 'wird gesendet' THEN 'Versand unterbrochen, vielleicht schon gesendet. Bitte im Gmail prüfen.' "
            "ELSE '' END WHERE status = 'freigegeben' RETURNING id").fetchall()
    return len(zeilen)


def liste(konto: dict, status: tuple[str, ...] = ("entwurf", "freigegeben", "fehler")) -> list[dict]:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        mails = verbindung.execute(f"SELECT {SPALTEN} FROM angebot_mails WHERE konto_id = %s AND status = ANY(%s) "
                                   "ORDER BY stueck DESC, haendler_name", (konto["id"], list(status))).fetchall()
        namen = {zeile["id"]: zeile["name"] for zeile in verbindung.execute(
            "SELECT id, name FROM angebot_listen WHERE konto_id = %s AND id = ANY(%s)",
            (konto["id"], list({nr for m in mails for nr in m["listen"]}))).fetchall()}
    return [{**m, "anhaenge": [namen[nr] for nr in m["listen"] if nr in namen]} for m in mails]


def zahl(konto: dict) -> dict:
    """Wie viele Entwürfe auf das Ja warten und wie viele gerade gesendet werden."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeilen = verbindung.execute("SELECT status, count(*) AS n FROM angebot_mails WHERE konto_id = %s GROUP BY status",
                                    (konto["id"],)).fetchall()
    stand = {z["status"]: z["n"] for z in zeilen}
    return {"entwuerfe": stand.get("entwurf", 0), "wird_gesendet": stand.get("freigegeben", 0), "fehler": stand.get("fehler", 0),
            "gesendet": stand.get("gesendet", 0)}


def aendere(konto: dict, mail_id: UUID, betreff: str, text: str, korrektur: str = "") -> bool:
    """korrektur: „von_hand“ oder der Wunsch aus dem Gespräch. Dann lernt Obtru aus der Änderung (Lektionen)."""
    if not betreff.strip() or not text.strip():
        raise ValueError("Betreff und Text dürfen nicht leer sein")
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        alt = verbindung.execute("SELECT haendler_name, betreff, text FROM angebot_mails WHERE id = %s AND konto_id = %s "
                                 "AND status IN ('entwurf', 'fehler')", (mail_id, konto["id"])).fetchone()
        if alt is None:
            return False
        verbindung.execute("UPDATE angebot_mails SET betreff = %s, text = %s, bearbeitet = true WHERE id = %s",
                           (betreff.strip()[:300], text.strip()[:20000], mail_id))
    if korrektur and (alt["text"].strip() != text.strip() or alt["betreff"].strip() != betreff.strip()):
        gedaechtnis.merke_korrektur(konto, "haendler_mail", "geaendert" if korrektur == "von_hand" else "wunsch",
                                    f"{alt['betreff']}\n\n{alt['text']}", f"{betreff}\n\n{text}",
                                    f"Mail an {alt['haendler_name']}" + ("" if korrektur == "von_hand" else f", Wunsch: {korrektur}"))
    return True


def verwirf(konto: dict, mail_id: UUID, von_hand: bool = False) -> bool:
    """Diese Mail geht nicht raus. Ihre Listen bekommt der Händler auch beim nächsten Schreiben nicht.
    von_hand: die Person hat es so gewollt, dann ist es eine Korrektur, aus der Obtru lernen kann."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        weg = verbindung.execute("UPDATE angebot_mails SET status = 'verworfen' WHERE id = %s AND konto_id = %s "
                                 "AND status IN ('entwurf', 'fehler') RETURNING id, haendler_name, stueck, betreff",
                                 (mail_id, konto["id"])).fetchone()
        if weg:
            verbindung.execute("UPDATE angebot_zuordnungen SET status = 'verworfen' WHERE mail_id = %s", (mail_id,))
    if weg:
        protokolliere(konto["firma_id"], "angebote", "mail_verworfen", konto["id"], einzelheiten={"mail": str(mail_id)})
        if von_hand:
            gedaechtnis.merke_korrektur(konto, "haendler_mail", "verworfen", worum=f"Mail an {weg['haendler_name']} ({weg['stueck']} Stück, "
                                        f"Betreff „{weg['betreff']}“) nicht gesendet")
    return weg is not None


def freigeben(konto: dict, mail_ids: list[UUID]) -> int:
    """Das Ja eines Menschen. Gibt zurück, wie viele Mails jetzt zum Senden bereitstehen."""
    if konto.get("demo_konto"):
        raise NichtErlaubt("Mit einem Test-Zugang gehen keine Mails an echte Händler. Lass dich mit einem eigenen Konto "
                           "mit Passwort einladen, dann geht es.")
    if anbindungen.gmail_zugang(konto) is None:
        raise NichtErlaubt("Gmail ist nicht verbunden. Das geht unter Mehr → Anbindungen.")
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        freigegeben = verbindung.execute(
            "UPDATE angebot_mails SET status = 'freigegeben', fehler = '', freigegeben_am = now(), freigegeben_von = %s "
            "WHERE id = ANY(%s) AND konto_id = %s AND status IN ('entwurf', 'fehler') RETURNING id",
            (konto["id"], list(mail_ids), konto["id"])).fetchall()
    protokolliere(konto["firma_id"], "angebote", "mails_freigegeben", konto["id"], einzelheiten={"mails": len(freigegeben)})
    return len(freigegeben)


def _naechste(konto: dict) -> dict | None:
    """Die nächste freigegebene Mail. Sie wird dabei als „in Arbeit“ markiert (fehler = '…'), damit sie nie doppelt geht."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return verbindung.execute(
            f"UPDATE angebot_mails SET fehler = 'wird gesendet' WHERE id = (SELECT id FROM angebot_mails WHERE konto_id = %s "
            "AND status = 'freigegeben' AND fehler = '' ORDER BY freigegeben_am, id LIMIT 1 FOR UPDATE SKIP LOCKED) "
            f"RETURNING {SPALTEN}", (konto["id"],)).fetchone()


def _ergebnis(konto: dict, mail: dict, message_id: str = "", fehler: str = "") -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        if fehler:
            verbindung.execute("UPDATE angebot_mails SET status = 'fehler', fehler = %s WHERE id = %s", (fehler[:300], mail["id"]))
            return
        verbindung.execute("UPDATE angebot_mails SET status = 'gesendet', fehler = '', message_id = %s, gesendet_am = now() WHERE id = %s",
                           (message_id[:300], mail["id"]))
        verbindung.execute("UPDATE angebot_zuordnungen SET status = 'gesendet' WHERE mail_id = %s", (mail["id"],))


async def sende_freigegebene(konto: dict) -> dict:
    """Sendet alle freigegebenen Mails, eine nach der anderen. Gibt zurück, wie viele gingen und wie viele nicht."""
    if konto["id"] in _sendet:
        return {"status": "laeuft_schon"}
    _sendet.add(konto["id"])
    try:
        async with agenten.lauf(konto, "post", "Mails an Händler senden") as lauf:
            ergebnis = await _sende_alle(konto, lauf)
            lauf.ergebnis = f"{ergebnis['gesendet']} gesendet" + (f", {ergebnis['fehler']} nicht" if ergebnis["fehler"] else "") + "."
            if lauf.gestoppt:
                lauf.ergebnis = f"Gestoppt. {lauf.ergebnis[:-1]}, {ergebnis['zurueck']} zurück auf Entwurf."
            lauf.vergessen = not ergebnis["gesendet"] and not ergebnis["fehler"]
            if ergebnis["fehler"] and not ergebnis["gesendet"]:
                lauf.fehler = f"Keine Mail ging raus, {ergebnis['fehler']} Fehler. Der Grund steht an der Mail."
    finally:
        _sendet.discard(konto["id"])
    return ergebnis


def halte_an(konto: dict) -> int:
    """Gestoppt: Freigegebene, noch nicht gesendete Mails der Person gehen zurück auf „Entwurf“."""
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        return len(verbindung.execute("UPDATE angebot_mails SET status = 'entwurf', freigegeben_am = NULL WHERE konto_id = %s "
                                      "AND status = 'freigegeben' AND fehler = '' RETURNING id", (konto["id"],)).fetchall())


async def _sende_alle(konto: dict, lauf) -> dict:
    gesendet = fehler = 0
    lauf.sanft = True                    # beim Stoppen: die aktuelle Mail fertig senden, dann aufhören
    gesamt = (await asyncio.to_thread(zahl, konto))["wird_gesendet"]
    zugang = await asyncio.to_thread(anbindungen.gmail_zugang, konto)
    einstellung = await asyncio.to_thread(ablage.einstellungen, konto)
    bcc = [einstellung["crm_bcc"]] if einstellung["crm_bcc"] else []
    while not lauf.gestoppt and (mail := await asyncio.to_thread(_naechste, konto)) is not None:
        lauf.schritt(f"Sende an {mail['haendler_name']} ({gesendet + fehler + 1} von {max(gesamt, gesendet + fehler + 1)})")
        if zugang is None or konto.get("demo_konto"):
            await asyncio.to_thread(_ergebnis, konto, mail, fehler="Gmail ist nicht verbunden oder ein Test-Zugang")
            fehler += 1
            continue
        try:
            dateien = []
            for nummer in mail["listen"]:
                gefunden = await asyncio.to_thread(ablage.hole, konto, nummer)
                if gefunden:
                    dateien.append({"name": gefunden["name"], "typ": gefunden["typ"], "daten": bytes(gefunden["daten"])})
            absender = email.utils.formataddr((konto["name"], zugang[0]))
            nachricht = anbieter.gmail.baue_mail(absender, [mail["an"]], mail["betreff"], mail["text"], dateien)
            kennung = await asyncio.to_thread(anbieter.gmail.sende, zugang[0], zugang[1], nachricht, bcc)
            await asyncio.to_thread(_ergebnis, konto, mail, kennung)
            await asyncio.to_thread(protokolliere, konto["firma_id"], "angebote", "mail_gesendet", konto["id"],
                                    einzelheiten={"mail": str(mail["id"]), "anhaenge": len(dateien), "bcc": bool(bcc)})
            gesendet += 1
        except anbieter.AnbieterFehler as grund:
            await asyncio.to_thread(_ergebnis, konto, mail, fehler=str(grund))
            fehler += 1
        await asyncio.sleep(PAUSE_SEKUNDEN)
    zurueck = await asyncio.to_thread(halte_an, konto) if lauf.gestoppt else 0
    return {"status": "gestoppt" if lauf.gestoppt else "fertig", "gesendet": gesendet, "fehler": fehler, "zurueck": zurueck}
