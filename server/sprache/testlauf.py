"""Ein Testlauf: Jede Aufnahme wird dem Gespräch vorgespielt, als würde gerade gesprochen.

So bekommt jede Einstellung genau dieselben Sätze, und die Zeiten sind vergleichbar.
"""

import asyncio
import time
from difflib import SequenceMatcher
from uuid import UUID

from psycopg.types.json import Jsonb

from server.anbieter import tuer as anbieter
from server.kern.tuer import firmen_verbindung
from server.sprache import anweisung, testsaetze, wissen
from server.sprache.festhalten import halte_fest, halte_gespraech_fest, halte_urteil_fest
from server.sprache.gespraech import Gespraech
from server.sprache.messung import Messung, auswertung

STUECK_BYTES = 2560            # 80 Millisekunden Ton
STUECK_SEKUNDEN = 0.08
MAX_WARTEN_SEKUNDEN = 14.0
VERALTET_MINUTEN = 20
VERALTET_REIHE_MINUTEN = 90
# Unter diesem Wert gilt ein Satz als abgeschnitten: Obtru ist ins Wort gefallen oder hat sich verhört.
GRENZE_VERSTANDEN = 0.8
_laufend: set[asyncio.Task] = set()


def verstanden(gesagt: str, gehoert: str) -> float:
    """Wie gut der erkannte Text zum eingesprochenen Satz passt, 0 bis 1."""
    def glatt(text: str) -> str:
        return "".join(zeichen for zeichen in text.lower() if zeichen.isalnum() or zeichen == " ").strip()
    return round(SequenceMatcher(None, glatt(gesagt), glatt(gehoert)).ratio(), 2)


async def spiele_satz(ton: bytes, einstellungen: dict, auftrag: str, schlafe=asyncio.sleep) -> dict:
    """Spielt eine Aufnahme in ein frisches Gespräch und gibt den Bericht der Antwort zurück."""
    voreilig = bool(einstellungen.get("voreilig", True))
    denker = anbieter.baue_denker(str(einstellungen.get("kopf") or "claude"))
    sprecher = await anbieter.baue_sprecher(einstellungen.get("stimme") or None, einstellungen.get("modell") or None,
                                            bool(einstellungen.get("laufend", True)))
    zuhoerer = anbieter.baue_zuhoerer(voreilig, einstellungen.get("schwelleEnde"), einstellungen.get("schwelleFrueh"))
    await zuhoerer.verbinde()
    berichte: list[dict] = []
    fertig = asyncio.Event()

    async def bei_antwort(bericht: dict) -> None:
        berichte.append(bericht)
        fertig.set()

    async def nichts(_) -> None:
        return None

    beginn = time.monotonic()
    ablauf = Gespraech(zuhoerer, denker, sprecher, auftrag, sende_ton=nichts, melde=nichts,
                       bei_antwort=bei_antwort, voreilig=voreilig)
    aufgabe = asyncio.create_task(ablauf.laufe())
    try:
        for anfang in range(0, len(ton), STUECK_BYTES):
            await ablauf.ton(ton[anfang:anfang + STUECK_BYTES])
            await schlafe(STUECK_SEKUNDEN)
        stille, ende = bytes(STUECK_BYTES), time.monotonic() + MAX_WARTEN_SEKUNDEN
        while not fertig.is_set() and time.monotonic() < ende:
            await zuhoerer.sende(stille)     # Stille zählt nicht als Sprechen
            await schlafe(STUECK_SEKUNDEN)
    finally:
        await zuhoerer.schliesse()
        aufgabe.cancel()
        try:
            await aufgabe
        except (asyncio.CancelledError, Exception):
            pass
    bericht = berichte[0] if berichte else {"fehler": "Keine Antwort innerhalb der Wartezeit", "schritte": {}}
    # Auch ein Testlauf hört zu, und das kostet: Dauer und Modell für die Abrechnung.
    return {**bericht, "hoersekunden": time.monotonic() - beginn, "zuhoermodell": zuhoerer.modell}


def _speichere(konto: dict, lauf_id: UUID, ergebnisse: list[dict], status: str) -> None:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        verbindung.execute("UPDATE sprach_testlaeufe SET ergebnisse = %s, status = %s WHERE id = %s",
                           (Jsonb(ergebnisse), status, lauf_id))


async def urteile(konto: dict, lauf_id: UUID, ergebnisse: list[dict]) -> None:
    """Lässt den Schiedsrichter die Antworten beurteilen und hängt sein Urteil an jeden Satz."""
    faelle = [e for e in ergebnisse if not e["fehler"]]
    if not faelle:
        return
    try:
        je_satz, verbrauch = await anbieter.bewerte_antworten(faelle)
    except anbieter.AnbieterFehler as fehler:
        for ergebnis in ergebnisse:
            ergebnis["urteil_fehler"] = str(fehler)
        return
    for ergebnis in ergebnisse:
        if ergebnis["nr"] in je_satz:
            ergebnis["urteil"] = je_satz[ergebnis["nr"]]
    await asyncio.to_thread(halte_urteil_fest, konto, verbrauch, str(lauf_id))


async def fuehre_aus(konto: dict, lauf_id: UUID, einstellungen: dict, aufnahmen: list[tuple[dict, bytes]]) -> None:
    auftrag = anweisung.baue(konto["name"], await asyncio.to_thread(wissen.fuer, konto))
    ergebnisse: list[dict] = []
    status = "fertig"
    gehoert = {"sekunden": 0.0, "modell": ""}
    try:
        for satz, ton in aufnahmen:
            try:
                bericht = await spiele_satz(ton, einstellungen, auftrag)
                gehoert["sekunden"] += bericht.get("hoersekunden", 0.0)
                gehoert["modell"] = bericht.get("zuhoermodell", gehoert["modell"])
                if "verbrauch" in bericht:
                    await asyncio.to_thread(halte_fest, konto, bericht, {**einstellungen, "testlauf": str(lauf_id)})
            except Exception as fehler:
                bericht = {"fehler": str(fehler), "schritte": {}}
            ergebnisse.append({
                "nr": satz["nr"], "text": satz["text"], "erwartet": satz["erwartet"],
                "gehoert": bericht.get("frage", ""), "antwort": bericht.get("antwort", ""),
                "verstanden": verstanden(satz["text"], bericht.get("frage", "")),
                "schritte": bericht.get("schritte", {}), "fehler": bericht.get("fehler", ""),
                "vorbereitet": bericht.get("vorbereitet", False),
            })
            await asyncio.to_thread(_speichere, konto, lauf_id, ergebnisse, "laeuft")
        await urteile(konto, lauf_id, ergebnisse)
    except asyncio.CancelledError:
        status = "abgebrochen"
        raise
    finally:
        await asyncio.shield(asyncio.to_thread(_speichere, konto, lauf_id, ergebnisse, status))
        if gehoert["sekunden"]:
            await asyncio.shield(asyncio.to_thread(
                halte_gespraech_fest, konto, round(gehoert["sekunden"] / 60, 2), gehoert["modell"]))


def zusammenfassung(ergebnisse: list[dict]) -> dict:
    messungen = [Messung(0.0, erster_ton=e["schritte"].get("antwortzeit"))
                 for e in ergebnisse if e.get("schritte", {}).get("antwortzeit") is not None]
    werte = auswertung(messungen)
    werte["anzahl"] = len(ergebnisse)
    werte["verstanden"] = round(sum(e["verstanden"] for e in ergebnisse) / len(ergebnisse), 2) if ergebnisse else None
    werte["fehler"] = sum(bool(e.get("fehler")) for e in ergebnisse)
    werte["abgeschnitten"] = sum(e["verstanden"] < GRENZE_VERSTANDEN for e in ergebnisse if not e.get("fehler"))
    beurteilt = [e["urteil"] for e in ergebnisse if e.get("urteil")]
    werte["beurteilt"] = len(beurteilt)
    werte["passt"] = sum(u["passt"] for u in beurteilt)
    werte["knapp"] = sum(u["knapp"] for u in beurteilt)
    return werte


def varianten(basis: dict) -> list[dict]:
    """Die Regler-Stellungen einer Reihe: Satzende scharf bis vorsichtig, Vorbereiten früh und üblich."""
    liste = []
    for ende in (0.5, 0.6, 0.7):
        for frueh in (0.3, 0.4):
            if frueh <= ende:
                liste.append({**basis, "voreilig": True, "schwelleEnde": ende, "schwelleFrueh": frueh})
    return liste


def rangliste(laeufe: list[dict]) -> list[dict]:
    """Ordnet die fertigen Läufe einer Reihe: erst brauchbar, dann schnell.

    Brauchbar heißt: nicht öfter ins Wort gefallen als die vorsichtigste Einstellung,
    und keine Antwort ausgefallen. Unter den brauchbaren gewinnt die schnellste Mitte.
    """
    fertig = [lauf for lauf in laeufe if lauf["status"] == "fertig" and lauf["zusammenfassung"]["mitte"] is not None]
    if not fertig:
        return []
    erlaubt = min(lauf["zusammenfassung"]["abgeschnitten"] for lauf in fertig)

    def brauchbar(lauf: dict) -> bool:
        z = lauf["zusammenfassung"]
        return z["abgeschnitten"] <= erlaubt and z["fehler"] == 0

    geordnet = sorted(fertig, key=lambda lauf: (not brauchbar(lauf), lauf["zusammenfassung"]["mitte"]))
    return [{"id": lauf["id"], "brauchbar": brauchbar(lauf), "einstellungen": lauf["einstellungen"],
             **{k: lauf["zusammenfassung"][k] for k in ("mitte", "im_ziel", "anzahl", "abgeschnitten", "passt", "beurteilt")}}
            for lauf in geordnet]


def _lege_an(konto: dict, einstellungen: list[dict], reihe: UUID | None) -> tuple[list[UUID], list[tuple[dict, bytes]]]:
    aufnahmen = [(satz, ton) for satz in testsaetze.saetze()
                 if (ton := testsaetze.lies_aufnahme(konto, satz["nr"])) is not None]
    if not aufnahmen:
        raise ValueError("Es ist noch kein Satz eingesprochen")
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        if verbindung.execute(
            "SELECT 1 FROM sprach_testlaeufe WHERE konto_id = %s AND status = 'laeuft' "
            "AND erstellt_am > now() - make_interval(mins => %s)", (konto["id"], VERALTET_MINUTEN)).fetchone():
            raise ValueError("Es läuft schon ein Test")
        ids = [verbindung.execute(
            "INSERT INTO sprach_testlaeufe (firma_id, konto_id, einstellungen, anzahl, reihe, status) "
            "VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
            (konto["firma_id"], konto["id"], Jsonb(wahl), len(aufnahmen), reihe, "laeuft" if nr == 0 else "wartet"),
        ).fetchone()["id"] for nr, wahl in enumerate(einstellungen)]
    return ids, aufnahmen


def _im_hintergrund(ablauf) -> None:
    aufgabe = asyncio.get_running_loop().create_task(ablauf)
    _laufend.add(aufgabe)
    aufgabe.add_done_callback(_laufend.discard)


def starte(konto: dict, einstellungen: dict) -> UUID:
    """Legt einen Testlauf an und lässt ihn im Hintergrund laufen."""
    ids, aufnahmen = _lege_an(konto, [einstellungen], None)
    _im_hintergrund(fuehre_aus(konto, ids[0], einstellungen, aufnahmen))
    return ids[0]


def starte_reihe(konto: dict, basis: dict) -> UUID:
    """Probiert die Regler der Reihe nach durch: dieselben Sätze, jede Stellung einmal."""
    from uuid import uuid4

    reihe, stellungen = uuid4(), varianten(basis)
    ids, aufnahmen = _lege_an(konto, stellungen, reihe)

    async def nacheinander() -> None:
        for lauf_id, wahl in zip(ids, stellungen):
            await asyncio.to_thread(_speichere, konto, lauf_id, [], "laeuft")
            await fuehre_aus(konto, lauf_id, wahl, aufnahmen)

    _im_hintergrund(nacheinander())
    return reihe


def liste(konto: dict) -> list[dict]:
    with firmen_verbindung(konto["firma_id"]) as verbindung:
        zeilen = verbindung.execute(
            "SELECT id, status, einstellungen, ergebnisse, anzahl, erstellt_am, reihe, "
            "erstellt_am < now() - make_interval(mins => CASE WHEN reihe IS NULL THEN %s ELSE %s END) AS veraltet "
            "FROM sprach_testlaeufe WHERE konto_id = %s ORDER BY erstellt_am DESC, id LIMIT 40",
            (VERALTET_MINUTEN, VERALTET_REIHE_MINUTEN, konto["id"])).fetchall()
    return [{
        "id": zeile["id"], "erstellt_am": zeile["erstellt_am"], "einstellungen": zeile["einstellungen"],
        "status": "abgebrochen" if zeile["status"] in ("laeuft", "wartet") and zeile["veraltet"] else zeile["status"],
        "geplant": zeile["anzahl"], "ergebnisse": zeile["ergebnisse"], "reihe": zeile["reihe"],
        "zusammenfassung": zusammenfassung(zeile["ergebnisse"]),
    } for zeile in zeilen]


def reihen(laeufe: list[dict]) -> list[dict]:
    """Fasst die Läufe je Reihe zusammen, mit Rangliste."""
    je_reihe: dict = {}
    for lauf in laeufe:
        if lauf["reihe"]:
            je_reihe.setdefault(lauf["reihe"], []).append(lauf)
    return [{"reihe": reihe, "laeufe": len(gruppe),
             "fertig": sum(lauf["status"] == "fertig" for lauf in gruppe),
             "laeuft": any(lauf["status"] in ("laeuft", "wartet") for lauf in gruppe),
             "rangliste": rangliste(gruppe)} for reihe, gruppe in je_reihe.items()]
