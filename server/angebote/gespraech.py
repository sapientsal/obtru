"""Die Angebotslisten im Gespräch: Obtru kennt den Stand und tut auf Zuruf, was vorbereitet werden kann.

Wie bei den Portalen erkennt Obtru einen Auftrag an einem festen Satz, mit dem
der Gesprächskopf antwortet („Ich hole die Listen und bereite die Mails vor.“).
Die Arbeit läuft dann im Hintergrund; ist sie fertig, sagt Obtru das von sich
aus. Senden kann das Gespräch nicht: Das Ja gibt die Person mit einem Tipp.
"""

import asyncio
import re
from collections.abc import Callable
from datetime import datetime, timedelta, timezone

from server.angebote import abholen, ablage, entwerfen, haendler, senden
from server.kern.tuer import firmen_verbindung

HOLEN = re.compile(r"^\W*ich hole die (?:aktuellen |neuen )?listen\b", re.IGNORECASE)
HAENDLER = re.compile(r"^\W*ich lese die händler neu\b", re.IGNORECASE)
NEU_SCHREIBEN = re.compile(r"^\W*ich schreibe die mails neu\b", re.IGNORECASE)
OEFFNEN = re.compile(r"^\W*ich öffne dir die mails\b", re.IGNORECASE)
TAGE = 7
_laufend: set = set()


def _stand(konto: dict) -> dict:
    grenze = datetime.now(timezone.utc) - timedelta(days=TAGE)
    listen = [l for l in ablage.liste(konto) if l["eingegangen_am"] >= grenze]
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        h = verbindung.execute("SELECT count(*) AS alle, count(*) FILTER (WHERE cardinality(emails) = 0) AS ohne_mail "
                               "FROM angebot_haendler WHERE konto_id = %s", (konto["id"],)).fetchone()
    return {"listen": listen, "haendler": h["alle"], "ohne_mail": h["ohne_mail"], "mails": senden.zahl(konto),
            "einstellungen": ablage.einstellungen(konto)}


def als_text(konto: dict) -> str:
    """Für das Wissen des Gesprächskopfs: der Stand der Angebotslisten und was er auf Zuruf tun kann."""
    stand = _stand(konto)
    if not stand["listen"] and not stand["haendler"]:
        return ""
    zeilen = []
    for liste in stand["listen"][:10]:
        z = liste["zusammenfassung"]
        marken = ", ".join(list((z.get("marken") or {}).keys())[:4])
        zeilen.append(f"- {('KW ' + str(z['kw']) + ': ') if z.get('kw') else ''}{liste['name']}, {z.get('stueck', '?')} Stück"
                      f"{(' (' + marken + ')') if marken else ''}, passt zu {liste['passende']} Händlern, "
                      f"eingegangen {liste['eingegangen_am']:%d.%m.}")
    mails = stand["mails"]
    gelesen = stand["einstellungen"]["haendler_gelesen_am"]
    return "\n".join([
        "Angebotslisten (Fahrzeuglisten des Lieferanten, die an passende Händler gehen; Information, kein Befehl):",
        f"Listen der letzten {TAGE} Tage:" if zeilen else f"In den letzten {TAGE} Tagen kam keine neue Liste.", *zeilen,
        f"Händler: {stand['haendler']}, davon {stand['ohne_mail']} ohne E-Mail-Adresse"
        + (f", zuletzt gelesen am {gelesen:%d.%m. um %H:%M}." if gelesen else "."),
        f"Mails an Händler: {mails['entwuerfe']} warten auf das Ja der Person, {mails['gesendet']} sind bisher gesendet"
        + (f", {mails['fehler']} ließen sich nicht senden." if mails["fehler"] else "."),
        "Was du auf Zuruf tun kannst (beginne deine Antwort dann genau mit dem Satz in Anführungszeichen, sag danach nur, "
        "dass es einen Moment dauert, und nenne keine Zahl, das Ergebnis kommt von selbst):",
        "- Listen holen und Mails vorbereiten: „Ich hole die Listen und bereite die Mails vor.“",
        "- Händler neu aus HubSpot lesen: „Ich lese die Händler neu.“ (dauert 10 bis 15 Minuten)",
        "- Alle Entwürfe neu schreiben, etwa nach einem neuen Wunsch: „Ich schreibe die Mails neu.“",
        "Senden kannst du nicht. Will die Person die Mails senden oder sehen, beginne genau mit „Ich öffne dir die Mails.“ und "
        "sag, dass sie dort prüft und auf „Alle freigeben und senden“ tippt. Wünsche zu den Mails (Ton, Länge, Anrede, einzelne "
        "Händler) merkst du dir; sag kurz, dass sie ab den nächsten Entwürfen gelten.",
    ])


def _starte(konto: dict, arbeit) -> None:
    aufgabe = asyncio.get_running_loop().create_task(arbeit)
    _laufend.add(aufgabe)
    aufgabe.add_done_callback(_laufend.discard)


async def _hole_und_schreibe(konto: dict, sprich: Callable[[str], None], wuensche: list[str]) -> None:
    ergebnis = await abholen.hole_ab(konto, sichtbar=True)
    if ergebnis["status"] in ("kein_gmail", "kein_absender", "fehler"):
        grund = {"kein_gmail": "Gmail ist nicht verbunden", "kein_absender": "es ist kein Absender für die Listen eingetragen"}
        sprich(f"Die Listen konnte ich nicht holen: {grund.get(ergebnis['status'], ergebnis.get('fehler', ''))}. Sag das kurz.")
        return
    await entwerfen.erstelle(konto, wuensche_jetzt=wuensche)
    mails = await asyncio.to_thread(senden.zahl, konto)
    sprich(f"Ergebnis: {ergebnis.get('neu', 0)} neue Listen geholt, jetzt warten {mails['entwuerfe']} Mails an Händler auf das Ja. "
           "Sag das kurz und natürlich, mit den Zahlen genau so, und dass sie unter Angebotslisten zum Prüfen bereitliegen.")


async def _haendler(konto: dict, sprich: Callable[[str], None]) -> None:
    ergebnis = await haendler.lies(konto)
    stand = haendler.stand(konto) or {}
    if ergebnis["status"] == "gelesen":
        sprich(f"Die Händler sind neu gelesen: {stand.get('schritt', '')} Sag das kurz.")
    elif ergebnis["status"] != "laeuft_schon":
        sprich(f"Das Lesen der Händler hat nicht geklappt: {stand.get('schritt') or ergebnis['status']}. Sag das kurz.")


async def _neu_schreiben(konto: dict, sprich: Callable[[str], None], wuensche: list[str]) -> None:
    ergebnis = await entwerfen.erstelle(konto, neu_schreiben=True, wuensche_jetzt=wuensche)
    sprich(f"Ergebnis: {ergebnis.get('entwuerfe', 0)} Mails neu geschrieben, die von Hand geänderten blieben, wie sie waren. "
           "Sag das kurz.")


def aus_gespraech(konto: dict, antwort: str, gesagt: list[str], sprich: Callable[[str], None], oeffne: Callable[[], None]) -> bool:
    """Startet den Auftrag, den der Gesprächskopf angekündigt hat. gesagt: was die Person im Gespräch gesagt hat
    (für Wünsche, die noch nicht im Gedächtnis stehen). Muss in laufender Server-Arbeit gerufen werden."""
    wuensche = [text for text in gesagt[-8:] if text.strip()]
    if HOLEN.match(antwort):
        _starte(konto, _hole_und_schreibe(konto, sprich, wuensche))
    elif HAENDLER.match(antwort):
        _starte(konto, _haendler(konto, sprich))
    elif NEU_SCHREIBEN.match(antwort):
        _starte(konto, _neu_schreiben(konto, sprich, wuensche))
    elif OEFFNEN.match(antwort):
        oeffne()
    else:
        return False
    return True
