"""Eine Lead-Recherche läuft: Der Recherche-Agent arbeitet den bestätigten Suchplan ab (Entscheidung 041, Schritt 2).

Die Stellen des Plans werden gleichzeitig durchsucht, jeder Fund wird sofort gespeichert. In der Stufe „gründlich“ folgen
Lückenrunden („Was fehlt noch?“), bis kaum Neues kommt. Der Lauf steht im Agenten-Tab und lässt sich stoppen
(Entscheidung 040); was bis dahin gefunden wurde, bleibt. Am Ende meldet sich Obtru aufs Handy.
"""

import asyncio
import logging

from server.agenten import tuer as agenten
from server.kern.tuer import protokolliere
from server.leads import ablage, finder, funde, kontakt, quellen
from server.mitteilungen import tuer as mitteilungen
from server.recherche import tuer as recherche

KONTAKTE_HOECHSTENS = 15              # so viele Firmen auf einmal
KONTAKTE_GLEICHZEITIG = 3
WENIG_NEUES = 2                       # bringt eine Lückenrunde weniger neue Funde, ist Schluss
LUECKE = ("Lückenrunde: Such gezielt nach Firmen und Orten, die noch fehlen. Nimm andere Suchwörter, andere Teile des Gebiets und "
          "andere Seiten als bisher.")
log = logging.getLogger(__name__)
_laufend: set = set()


def satz(gefunden: list[dict], gescheitert: int = 0, aussortiert: int = 0) -> str:
    """Das Ergebnis in einem Satz, etwa „5 Firmen und 2 Orte gefunden, 3 davon doppelt belegt.“"""
    firmen, orte = sum(f["art"] == "firma" for f in gefunden), sum(f["art"] == "ort" for f in gefunden)
    teile = [f"{firmen} {'Firma' if firmen == 1 else 'Firmen'}" if firmen else "", f"{orte} {'Ort' if orte == 1 else 'Orte'}" if orte else ""]
    was = " und ".join(t for t in teile if t)
    text = f"{was} gefunden, {sum(f['stufe'] == 'belegt' for f in gefunden)} davon doppelt belegt." if was \
        else "Nichts gefunden, das zum Auftrag passt und aktuell ist."
    text += f" {aussortiert} aussortiert (zu alt, gesperrte Quelle oder unvollständig)." if aussortiert else ""
    return text + (f" {gescheitert} {'Stelle hat' if gescheitert == 1 else 'Stellen haben'} nicht geklappt." if gescheitert else "")


async def _suche_alles(konto: dict, eintrag: dict, lauf) -> tuple[int, int, list[str]]:
    """Arbeitet den Plan ab. Gibt die Kosten, die Zahl der gescheiterten Stellen und das Aussortierte (mit Grund) zurück."""
    stufe, regeln, auftrag = eintrag["stufe"], quellen.STUFEN[eintrag["stufe"]], eintrag["auftrag"]
    sucher = eintrag["plan"]["sucher"][:regeln["sucher"]]
    gesamt, stand, weg, je_stelle = len(sucher) + regeln["lueckenrunden"], {"fertig": 0, "kosten": 0}, [], []

    async def einer(stelle: dict, bekannt: list[str]) -> int:
        ergebnis = await finder.suche(konto, auftrag, stelle, stufe, bekannt)
        stand["kosten"] += ergebnis["kosten_mikro"]
        weg.extend(ergebnis["verworfen"])
        je_stelle.append(f"{stelle['quellenart']}: {len(ergebnis['funde'])} gemeldet")
        return sum([await asyncio.to_thread(funde.speichere, konto, eintrag["id"], fund) for fund in ergebnis["funde"]])

    async def gemeldet(stelle: dict) -> int:
        try:
            return await einer(stelle, [])
        finally:
            stand["fertig"] += 1
            lauf.schritt(f"Stelle {stand['fertig']} von {gesamt} durchsucht: {quellen.QUELLENARTEN[stelle['quellenart']][1]}", stand["fertig"], gesamt)

    lauf.schritt(f"Suche an {len(sucher)} Stellen gleichzeitig", 0, gesamt)
    ergebnisse = await asyncio.gather(*(gemeldet(s) for s in sucher), return_exceptions=True)
    fehler = [e for e in ergebnisse if isinstance(e, BaseException)]
    for e in fehler:
        log.error("Eine Stelle der Lead-Recherche ist gescheitert", exc_info=e)
    if fehler and len(fehler) == len(sucher):
        raise fehler[0]
    for runde in range(regeln["lueckenrunden"]):
        bekannt = [f["name"] for f in await asyncio.to_thread(funde.liste, konto, eintrag["id"])]
        stelle = {**sucher[runde % len(sucher)], "wozu": LUECKE}
        lauf.schritt(f"Lückenrunde {runde + 1} von {regeln['lueckenrunden']}: Was fehlt noch?", len(sucher) + runde, gesamt)
        try:
            neu = await einer(stelle, bekannt)
        except recherche.GrenzeErreicht:
            break
        if neu < WENIG_NEUES:
            break
    log.info("Lead-Recherche %s: %s", eintrag["id"], "; ".join(je_stelle))
    return stand["kosten"], len(fehler), [*weg, *je_stelle]


async def fuehre_aus(konto: dict, eintrag: dict) -> str:
    """Ein ganzer Lauf vom Start bis zur Mitteilung. Gibt den Status zurück: fertig, fehler oder gestoppt."""
    nummer, kosten, gescheitert, weg, status, ergebnis = eintrag["id"], 0, 0, [], "fertig", ""
    await asyncio.to_thread(ablage.setze_status, konto, nummer, "laeuft")
    try:
        async with agenten.lauf(konto, "recherche", f"Leads: {eintrag['auftrag']['ziel']}"[:200]) as lauf:
            kosten, gescheitert, weg = await _suche_alles(konto, eintrag, lauf)
            ergebnis = lauf.ergebnis = satz(await asyncio.to_thread(funde.liste, konto, nummer), gescheitert, sum("gemeldet" not in w for w in weg))
    except asyncio.CancelledError:
        status, ergebnis = "gestoppt", "Gestoppt. " + satz(await asyncio.to_thread(funde.liste, konto, nummer))
    except recherche.GrenzeErreicht:
        status, ergebnis = "fehler", "Die KI-Aufrufe dieses Monats sind aufgebraucht."
    except Exception as fehler:
        log.exception("Lead-Recherche gescheitert")
        status, ergebnis = "fehler", f"Die Suche hat nicht geklappt: {str(fehler)[:200] or type(fehler).__name__}"
    await asyncio.to_thread(ablage.setze_status, konto, nummer, status, ergebnis, kosten)
    await asyncio.to_thread(protokolliere, konto["firma_id"], "leads", f"recherche_{status}", konto["id"],
                            einzelheiten={"auftrag": str(nummer), "stufe": eintrag["stufe"], "kosten_mikro": kosten, "ergebnis": ergebnis, "aussortiert_und_je_stelle": weg[:40]})
    if status == "fertig":
        await asyncio.to_thread(mitteilungen.melde, konto, "antworten", "Lead-Recherche fertig", ergebnis, "leads", f"leads:{nummer}:{kosten}")
    return status


async def suche_kontakte(konto: dict, gesucht: list[dict], auftraege: dict) -> str:
    """Kontakt-Recherche für eine oder mehrere Firmen als Lauf des Recherche-Agenten. Gibt das Ergebnis in einem Satz zurück."""
    gesucht = [f for f in gesucht if f["art"] == "firma"][:KONTAKTE_HOECHSTENS]
    nummern, stand, schranke = [f["id"] for f in gesucht], {"fertig": 0, "kosten": 0, "gefunden": 0, "fehler": 0}, asyncio.Semaphore(KONTAKTE_GLEICHZEITIG)
    profil = await asyncio.to_thread(ablage.profil, konto)
    await asyncio.to_thread(funde.setze_kontakt_stand, konto, nummern, "laeuft")
    aufgabe = f"Kontakt suchen: {gesucht[0]['name']}" if len(gesucht) == 1 else f"Kontakte für {len(gesucht)} Firmen suchen"
    ergebnis = ""

    async def eine(fund: dict, lauf) -> None:
        async with schranke:
            try:
                gefunden = await kontakt.suche(konto, fund, auftraege[fund["auftrag_id"]], profil)
                wie = await asyncio.to_thread(funde.speichere_kontakt, konto, fund["id"], gefunden)
                stand["kosten"] += gefunden["kosten_mikro"]           # erst nach dem Warten zählen: mehrere Firmen laufen gleichzeitig
                stand["gefunden"] += wie == "gefunden"
            except asyncio.CancelledError:
                raise
            except Exception:
                log.exception("Kontakt-Recherche für eine Firma gescheitert")
                stand["fehler"] += 1
                await asyncio.to_thread(funde.setze_kontakt_stand, konto, [fund["id"]], "fehler")
            stand["fertig"] += 1
            lauf.schritt(f"Firma {stand['fertig']} von {len(gesucht)}: {fund['name']}", stand["fertig"], len(gesucht))

    try:
        async with agenten.lauf(konto, "recherche", aufgabe[:200]) as lauf:
            await asyncio.gather(*(eine(f, lauf) for f in gesucht))
            ergebnis = lauf.ergebnis = (f"Kontakt für {stand['gefunden']} von {len(gesucht)} Firmen gefunden."
                                        + (f" {stand['fehler']} hat nicht geklappt." if stand["fehler"] else ""))
    except asyncio.CancelledError:
        ergebnis = "Gestoppt."
    offen = [f["id"] for f in await asyncio.to_thread(funde.liste, konto) if f["id"] in nummern and f["kontakt_stand"] == "laeuft"]
    await asyncio.to_thread(funde.setze_kontakt_stand, konto, offen, "")
    await asyncio.to_thread(protokolliere, konto["firma_id"], "leads", "kontakte_gesucht", konto["id"],
                            einzelheiten={"firmen": len(gesucht), "gefunden": stand["gefunden"], "kosten_mikro": stand["kosten"]})
    return ergebnis


def _im_hintergrund(ablauf) -> None:
    aufgabe = asyncio.get_running_loop().create_task(ablauf)
    _laufend.add(aufgabe)
    aufgabe.add_done_callback(_laufend.discard)


def starte_kontakte(konto: dict, gesucht: list[dict], auftraege: dict) -> None:
    """Startet die Kontakt-Recherche im Hintergrund. Muss in laufender Server-Arbeit gerufen werden."""
    _im_hintergrund(suche_kontakte(konto, gesucht, auftraege))


def starte(konto: dict, eintrag: dict) -> None:
    """Startet den Lauf im Hintergrund. Muss in laufender Server-Arbeit gerufen werden."""
    aufgabe = asyncio.get_running_loop().create_task(fuehre_aus(konto, eintrag))
    _laufend.add(aufgabe)
    aufgabe.add_done_callback(_laufend.discard)
