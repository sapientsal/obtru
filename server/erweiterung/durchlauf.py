"""Der durchgehende Lauf des Browser-Agenten: eine Aufgabe, ein Gespräch mit dem Modell (Entscheidung 048).

Die alte Schleife (schritte.py) fragt für jeden Schritt neu: „hier ist die Seite, was jetzt?“. Hier führt das Modell
die ganze Aufgabe in einem Gespräch: Es ruft Handgriffe auf (handgriffe.py), das Programm prüft und führt sie aus wie
bisher (regeln.py, schritte.fuehre_aus) und zeigt danach die Seite neu. Das Modell behält, was es getan und gemerkt
hat; nur alte Ansichten von Seiten werden ausgeblendet, damit ein langer Lauf bezahlbar bleibt. Statt einer kleinen
Schrittzahl begrenzt eine Kostengrenze die Aufgabe. Rechte, Freigaben und das Ja der Person bleiben im Programm.
"""

import asyncio
from collections.abc import Callable

from server.agenten import tuer as agenten
from server.anbieter import tuer as anbieter
from server.erweiterung import adressen, erfahrung, handgriffe, leitung, lesen, orte, schritte
from server.erweiterung.denken import GrenzeErreicht, Schritt, zaehle
from server.gedaechtnis import tuer as gedaechtnis
from server.kern.tuer import berechne_kosten, buche_verbrauch, grenze_erreicht
from server.rueckmeldung import tuer as rueckmeldung

HOECHSTENS_RUNDEN = 90              # beim Erledigen: genug für ein Konto mit vielen Einträgen
HOECHSTENS_BEIM_ANSEHEN = 30
KOSTEN_GRENZE_MIKRO = 1_500_000     # 1,50 Dollar je Aufgabe; danach muss das Modell mit dem antworten, was es hat
MUEHE = "medium"
EINGESCHALTET = True                # seit 0.96.0 für die Testphase an (Messung in docs/stand.md); False bringt alle zurück auf die alte Schleife
NUR_EINER = "Nicht ausgeführt: Je Zug nur ein Handgriff, der die Seite verändert. Sieh dir erst die neue Ansicht an."
MAHNUNG = "Ruf einen Handgriff auf. Bist du am Ende, ruf fertig auf."
SCHLUSS = "Die Grenze für diese Aufgabe ist erreicht. Antworte jetzt in zwei bis fünf Sätzen: was erledigt ist und was noch fehlt."


def an(konto: dict) -> bool:
    """Für wen der durchgehende Lauf gilt: wenn er eingeschaltet ist, vorerst für die Konten in der Testphase. Alle anderen behalten die alte Schleife."""
    return EINGESCHALTET and rueckmeldung.in_testphase(konto)


def _auftakt(frage: str, vorher: list[str], bekannt: list[str], kennt: dict, angaben: str) -> str:
    """Womit das Gespräch beginnt: die Aufgabe und was Obtru dazu schon weiß."""
    teile = [f"AUFGABE der Person (aus der Spracherkennung): {frage[:1600]}"]
    if vorher:
        teile.append("Zuvor hat sie gesagt: " + " / ".join(t[:300] for t in vorher[-3:]))
    if bekannt:
        teile.append("Bekannte Namen (Websites und Namen der Person): " + ", ".join(bekannt[:30]))
    teile.append(_erfahrung(kennt))
    if angaben:
        teile.append("Was du über die Person und ihre Firma weißt (für Formulare; Passwörter und Zahlungsdaten stehen dort nie):\n" + angaben)
    return "\n\n".join(teil for teil in teile if teil)


def _erfahrung(kennt: dict) -> str:
    """Was Obtru von dieser Website schon kennt, als Text für das Modell."""
    wege = "\n".join(f"- „{w['aufgabe'][:160]}“: {str(w['weg'])[:600]}" for w in kennt.get("wege", []))
    seiten = "\n".join(f"- {s['titel'][:80]}: {s['adresse']}" for s in kennt.get("unterseiten", []))
    return "\n\n".join(teil for teil in (
        f"So bist du auf dieser Website früher bei ähnlichen Aufgaben ans Ziel gekommen:\n{wege}" if wege else "",
        f"Seiten dieser Website, auf denen du für die Person schon warst (dorthin kannst du mit oeffne springen):\n{seiten}" if seiten else "") if teil)


def _abdruck(seite: dict) -> tuple:
    return seite["adresse"], seite["text"][:3000], len(seite["stellen"])


def _zahl(wert: object) -> int:
    try:
        return int(wert or 0)
    except (TypeError, ValueError):
        return 0


async def _schleife(konto: dict, frage: str, adresse: str | None, vorher: list[str], lauf, handeln: bool, frag, melde: Callable[[dict], None],
                    nachtrag: Callable[[], list[str]] | None) -> dict:
    bisher: list[str] = []
    belege: list[str] = []
    ausgefuellt: dict[str, str] = {}
    besucht: dict[str, str] = {}

    def notiere(satz: str) -> None:
        bisher.append(satz)
        lauf.schritt(satz[:200])
        melde({"schritt": satz})

    gelesen = await lesen.hole(konto, adresse, mit_stellen=True, handeln=handeln, sehen=True)
    if gelesen["stand"] != "gelesen":
        return {"stand": gelesen["stand"], "schritte": bisher}
    seite = gelesen["seite"]
    if not seite["text"] and not seite["stellen"]:
        return {"stand": "leer", "adresse": seite["adresse"], "schritte": bisher}
    erster_bereich = adressen.bereich(seite["adresse"])
    kennt = {**await asyncio.to_thread(erfahrung.fuer, konto, erster_bereich, frage), "bereich": erfahrung.stamm(erster_bereich)}
    bekannt = orte.namen(await asyncio.to_thread(orte.liste, konto))
    angaben = (await asyncio.to_thread(gedaechtnis.als_text, konto))[:schritte.ANGABEN_ZEICHEN]
    besucht[seite["adresse"]] = seite["titel"]
    lauf.schritt(f"Liest {erster_bereich}")
    melde({"liest": erster_bereich})
    erste = [{"type": "text", "text": _auftakt(frage, vorher, bekannt, kennt, angaben)}, *handgriffe.ansicht(seite, gelesen.get("bild"))]
    verlauf: list[dict] = [{"role": "user", "content": erste}]
    offen = (erste, 1)               # wo im Verlauf die neueste Ansicht steht: Sie wird ausgeblendet, sobald eine neuere da ist

    async def schliesse(ergebnis: dict) -> dict:
        geklappt = ergebnis.get("stand") == "gelesen" and bool(ergebnis.get("steht_auf_der_seite"))
        await asyncio.to_thread(erfahrung.merke, konto, erster_bereich, frage, bisher, besucht, geklappt)
        return ergebnis

    def ende(antwort: str, erledigt: bool) -> dict:
        antwort = " ".join(antwort.split())[:schritte.HOECHSTENS_ANTWORT + 300]
        liegt = f" {len(belege)} Beleg{'e liegen' if len(belege) != 1 else ' liegt'} in Obtru unter Heute bereit." if belege else ""
        return {"stand": "gelesen", "adresse": seite["adresse"], "titel": seite["titel"], "schritte": bisher, "steht_auf_der_seite": erledigt and bool(antwort),
                "antwort": (antwort or f"Ich bin nach {len(bisher)} Schritten nicht ans Ziel gekommen.") + liegt, "belege": belege}

    grenze, kosten, gemahnt = HOECHSTENS_RUNDEN if handeln else HOECHSTENS_BEIM_ANSEHEN, 0.0, False
    auftrag, werkzeuge = handgriffe.anweisung(konto.get("name", ""), handeln), handgriffe.werkzeuge(handeln)
    for runde in range(grenze + 1):
        if await asyncio.to_thread(grenze_erreicht, konto["firma_id"], "ki_aufrufe"):
            raise GrenzeErreicht("Die KI-Aufrufe dieses Monats sind aufgebraucht")
        letzte = runde == grenze or kosten >= KOSTEN_GRENZE_MIKRO
        if letzte:
            verlauf[-1]["content"].append({"type": "text", "text": SCHLUSS})
        beitrag, aufrufe, text, verbrauch = await anbieter.agentenrunde(auftrag, werkzeuge, verlauf, MUEHE, letzte)
        preis = berechne_kosten({"denken": verbrauch, "sprechen": {}})["summe"] or 0
        kosten += preis
        zaehle(preis)
        await asyncio.to_thread(buche_verbrauch, konto["firma_id"], ki_aufrufe=1, kosten_mikro=preis)
        if not aufrufe:
            if letzte or gemahnt or not beitrag:
                return await schliesse(ende(text, False))
            gemahnt = True
            verlauf += [{"role": "assistant", "content": beitrag}, {"role": "user", "content": [{"type": "text", "text": MAHNUNG}]}]
            continue
        verlauf.append({"role": "assistant", "content": beitrag})
        ergebnisse, bewegt, neu_lesen, neu_sehen, klick, schluss = [], False, False, False, False, None
        bereich = adressen.bereich(seite["adresse"])
        for aufruf in aufrufe:
            name, eingabe = aufruf["name"], aufruf["eingabe"]
            if schluss or (bewegt and name != "merke"):
                satz = NUR_EINER
            elif name == "fertig":
                schluss, satz = ende(str(eingabe.get("antwort") or ""), eingabe.get("erledigt") is True), "Beendet."
            elif name == "merke":
                satz = f"Gemerkt: {' '.join(str(eingabe.get('notiz') or '').split())[:400]}"
                notiere(satz)
            elif name == "sichere":
                satz = await schritte._sichere(konto, Schritt(art="sichere", text=str(eingabe.get("name") or "")), seite, belege)
                notiere(satz)
            elif name == "oeffne":
                satz = await schritte._oeffne(konto, Schritt(art="oeffne", text=str(eingabe.get("adresse") or "")), " ".join([frage, *vorher]),
                                             [*kennt.get("unterseiten", []), *({"adresse": a} for a in besucht)])      # auch Seiten, auf denen er in dieser Aufgabe schon war
                notiere(satz)
                bewegt = neu_lesen = neu_sehen = True
            elif name in ("frage", "uebergib") and handeln:
                stand, satz = await schritte._frage_person(Schritt(art=name, text=str(eingabe.get("text") or "")), bereich, frag)
                if stand:
                    return await schliesse({"stand": stand, "schritte": bisher})
                notiere(satz)
                neu_lesen = True
            elif name in ("klicke", "tippe", "fuelle", "blaettere", "zurueck"):
                felder = eingabe.get("felder") if isinstance(eingabe.get("felder"), list) else []
                einzelne = ([Schritt(art="tippe", stelle=_zahl(f.get("stelle")), text=str(f.get("text") or "")) for f in felder[:schritte.HOECHSTENS_FELDER] if isinstance(f, dict)]
                            if name == "fuelle" else [Schritt(art=name, stelle=_zahl(eingabe.get("stelle")), text=str(eingabe.get("text") or ""), absenden=eingabe.get("absenden") is True)])
                saetze = [] if einzelne else ["Nichts ausgefüllt: Es waren keine Felder genannt"]
                for einzelner in einzelne:
                    fehler, was = await schritte.fuehre_aus(konto, seite, einzelner, handeln, frag, ausgefuellt)
                    if fehler in ("gestoppt", "getrennt"):
                        return await schliesse({"stand": fehler, "schritte": bisher})
                    saetze.append(was + (f" (ging nicht: {fehler})" if fehler else ""))
                    notiere(saetze[-1])
                    neu_sehen = neu_sehen or bool(fehler) or name == "zurueck" or "geöffnet (" in was
                    klick = klick or (name == "klicke" and not fehler and "angeklickt" in was)
                satz, bewegt, neu_lesen = "; ".join(saetze), True, True
            else:
                satz = f"Den Handgriff {name} gibt es hier nicht."
            ergebnisse.append({"type": "tool_result", "tool_use_id": aufruf["id"], "content": [{"type": "text", "text": satz}]})
        if schluss:
            return await schliesse(schluss)
        hinweise = []
        for satz in (nachtrag() if nachtrag else []):
            # Die Person hat unterwegs etwas ergänzt. Erlaubnisse (welche Website sie genannt hat) prüft das Programm auch an diesem Satz.
            frage = f"{frage} {satz}"
            notiere(f"Die Person hat ergänzt: „{satz[:200]}“")
            hinweise.append(f"Die Person hat eben ergänzt (gilt vor allem Früheren, arbeite an derselben Stelle weiter): {satz}")
        if neu_lesen:
            if bewegt:
                await asyncio.sleep(schritte.PAUSE_SEKUNDEN)
            gelesen = await lesen.hole(konto, None, mit_stellen=True, handeln=handeln, sehen=neu_sehen)
            if gelesen["stand"] == "gelesen" and not neu_sehen and gelesen["seite"]["adresse"] != seite["adresse"]:
                gelesen = await lesen.hole(konto, None, mit_stellen=True, handeln=handeln, sehen=True)      # eine neue Seite: einmal mit Foto
            if gelesen["stand"] != "gelesen":
                return await schliesse({"stand": gelesen["stand"], "schritte": bisher})
            neue = gelesen["seite"]
            if klick and _abdruck(neue) == _abdruck(seite):
                bisher[-1] += " (die Seite hat sich dadurch nicht verändert)"
                hinweise.append("Die Seite hat sich durch den Klick nicht verändert.")
            besucht[neue["adresse"]] = neue["titel"]
            neuer_bereich = adressen.bereich(neue["adresse"])
            if erfahrung.stamm(neuer_bereich) != kennt["bereich"]:
                kennt = {**await asyncio.to_thread(erfahrung.fuer, konto, neuer_bereich, frage), "bereich": erfahrung.stamm(neuer_bereich)}
                hinweise.append(_erfahrung(kennt))
            lauf.schritt(f"Liest {neuer_bereich}")
            melde({"liest": neuer_bereich})
            inhalt, ab = offen
            inhalt[ab:] = [handgriffe.ausgeblendet(seite)]
            letztes = ergebnisse[-1]["content"]
            offen, seite = (letztes, len(letztes)), neue
            letztes += handgriffe.ansicht(neue, gelesen.get("bild"), "\n".join(h for h in hinweise if h))
        elif hinweise:
            ergebnisse[-1]["content"].append({"type": "text", "text": "\n".join(hinweise)})
        verlauf.append({"role": "user", "content": ergebnisse})
    return await schliesse(ende("", False))


async def erledige(konto: dict, frage: str, adresse: str | None = None, vorher: list[str] | None = None, handeln: bool = False,
                   frag=None, melde: Callable[[dict], None] | None = None, nachtrag: Callable[[], list[str]] | None = None) -> dict:
    """Wie schritte.erledige, aber als durchgehender Lauf: dieselben Eingaben, dasselbe Ergebnis ({stand, schritte, …})."""
    if not leitung.verbunden(konto):
        return {"stand": "getrennt", "schritte": []}
    name = adressen.bereich(adresse) if adresse else "die offene Seite"
    aufgabe = f"Erledigt im Chrome: {frage}" if handeln else f"Liest {name} im Chrome: {frage}"
    try:
        async with agenten.lauf(konto, "browser", aufgabe[:200]) as lauf:
            ergebnis = await _schleife(konto, frage, adresse, vorher or [], lauf, handeln, frag, melde or (lambda _: None), nachtrag)
            lauf.ergebnis = ergebnis.get("antwort", "")[:300] or {"gestoppt": "Gestoppt.", "abgesagt": "Abgesagt."}.get(ergebnis["stand"], "Nicht erledigt.")
            return ergebnis
    except asyncio.CancelledError:
        return {"stand": "gestoppt", "schritte": []}
