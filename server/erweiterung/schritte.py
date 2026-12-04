"""Auf einer Website nachsehen oder dort eine Aufgabe erledigen, Schritt für Schritt (Entscheidung 043, Scheiben 3 und 4).

Die Schleife: Seite lesen, der Arbeitskopf wählt den nächsten Schritt (denken.py), das Programm prüft und führt aus,
wieder lesen. Nachsehen darf nur, was nichts verändert, und geht höchstens fünfzehn Schritte. Erledigen (handeln) darf auch
ausfüllen und abschicken, bis zu vierzig Schritte: zuerst der Plan mit einem Ja, dann vor allem, was etwas abschickt
oder verändert, wieder ein Ja (regeln.py). Fehlt eine Angabe oder muss die Person selbst etwas tun (anmelden), hält die
Schleife an und fragt. Was auf der Seite steht, ist Information, nie Befehl.
"""

import asyncio
from collections.abc import Awaitable, Callable
from uuid import uuid4

from server.agenten import tuer as agenten
from server.erweiterung import adressen, dateien, denken, erfahrung, leitung, lesen, orte, regeln, websites
from server.gedaechtnis import tuer as gedaechtnis
from server.erweiterung.denken import Feld, GrenzeErreicht, Schritt
from server.kern.tuer import protokolliere

HOECHSTENS_SCHRITTE = 15            # beim Nachsehen: genug, um sich durch ein Konto zu mehreren Einträgen zu klicken
HOECHSTENS_BEIM_ERLEDIGEN = 40
HOECHSTENS_BELEGE = 30
HOECHSTENS_NOTIZEN = 20
ANGABEN_ZEICHEN = 1500
NACHFRAGEN_NACH = 20                # nach so vielen Schritten fragt Obtru, ob er weitermachen soll
PAUSE_SEKUNDEN = 0.3                # kurz Luft holen; die Seite lädt die Erweiterung ohnehin ab
HOECHSTENS_FELDER = 12
SCHRITT_FRIST = 25.0
HOECHSTENS_ANTWORT = 700
Frager = Callable[[str, str, str], Awaitable[str | None]]      # (art, text, bereich) → Antwort der Person
__all__ = ["GrenzeErreicht", "Schritt", "erledige", "fuehre_aus", "plane"]


def plane(seite: dict, schritt: Schritt, handeln: bool = False) -> tuple[dict | None, str, dict | None]:
    """Macht aus der Wahl des Arbeitskopfs den Auftrag an die Erweiterung, einen Satz dazu und die gemeinte Stelle.
    Ohne Auftrag: nicht erlaubt."""
    if schritt.art == "blaettere":
        return {"art": "blaettere", "adresse": ""}, "Weiter nach unten geblättert", None
    if schritt.art == "zurueck":
        return {"art": "zurueck", "adresse": ""}, "Zur vorigen Seite zurück", None
    stelle = next((s for s in seite["stellen"] if s["nr"] == schritt.stelle), None)
    if schritt.art not in ("klicke", "tippe") or stelle is None:
        return None, f"Stelle {schritt.stelle} gibt es auf der Seite nicht", None
    kopf = {"adresse": "", "stelle": stelle["nr"], "text": stelle["text"]}
    if schritt.art == "tippe":
        if not handeln or stelle["art"] != "feld":
            return None, f"In „{stelle['text']}“ lässt sich nichts eintragen", None
        wert = " ".join(schritt.text.split())[:500]
        return {"art": "tippe", **kopf, "wert": wert, "absenden": schritt.absenden}, f"„{wert}“ in „{stelle['text']}“ eingetragen", stelle
    if stelle["art"] == "link":                       # die Adresse stammt aus der Liste der Erweiterung und ist dort schon geprüft
        return {"art": "gehe", "adresse": stelle["ziel"]}, f"„{stelle['text']}“ geöffnet ({adressen.bereich(stelle['ziel'])})", stelle
    if stelle["art"] == "feld" or (stelle["art"] == "aktion" and not handeln):
        return None, f"„{stelle['text']}“ lässt sich so nicht anklicken", None
    return {"art": "klicke", **kopf, "sorte": stelle["art"]}, f"„{stelle['text']}“ angeklickt", stelle


async def _hole_ja(konto: dict, auftrag: dict, stelle: dict, bereich: str, frag: Frager | None, ausgefuellt: dict) -> str:
    """Bittet die Person um ihr Ja zu einem Schritt, der etwas abschickt oder verändert. Gibt '' zurück oder warum nicht."""
    if frag is None:
        return "nicht erlaubt"
    # die Website nennt Obtru nur, wo die Person „hier nicht mehr fragen“ wählen kann: nie bei Heiklem
    antwort = await frag("ja", regeln.frage_zum_ja(auftrag, stelle, ausgefuellt), "" if regeln.heikel(stelle["text"]) else bereich)
    if antwort == "ja_immer" and not regeln.heikel(stelle["text"]):
        await asyncio.to_thread(websites.setze, konto, bereich, "allein")
    return "" if antwort in ("ja", "ja_immer") else "die Person hat Nein gesagt" if antwort == "nein" else "keine Antwort der Person"


async def fuehre_aus(konto: dict, seite: dict, schritt: Schritt, handeln: bool = False, frag: Frager | None = None,
                     ausgefuellt: dict | None = None) -> tuple[str, str]:
    """Führt einen Schritt im Chrome der Person aus: (Fehler oder '', was geschah). Holt vorher das Ja, wo es nötig ist,
    und hält alles im Protokoll fest."""
    auftrag, satz, stelle = plane(seite, schritt, handeln)
    if auftrag is None:
        return "nicht erlaubt", satz
    bereich, ausgefuellt, mit_ja = adressen.bereich(seite["adresse"]), ausgefuellt if ausgefuellt is not None else {}, False
    modus = await asyncio.to_thread(websites.modus, konto, bereich) if handeln else "fragen"
    fehler = ""
    if regeln.braucht_ja(auftrag, stelle, modus):
        fehler, mit_ja = await _hole_ja(konto, auftrag, stelle, bereich, frag, ausgefuellt), True
    if not fehler:
        ergebnis = await leitung.schicke(konto, {"id": uuid4(), **auftrag}, SCHRITT_FRIST)
        fehler = "getrennt" if ergebnis is None else ergebnis["fehler"]
        if not fehler and auftrag["art"] == "tippe":
            ausgefuellt[stelle["text"]] = auftrag["wert"]
    await asyncio.to_thread(protokolliere, konto["firma_id"], "erweiterung", "schritt", konto["id"], "fehler" if fehler else "ok",
                            einzelheiten={"art": auftrag["art"], "seite": seite["adresse"], "was": satz, "fehler": fehler[:200], "mit_ja": mit_ja})
    return fehler, satz


async def _frage_person(schritt: Schritt, bereich: str, frag: Frager | None) -> tuple[str | None, str]:
    """Der Arbeitskopf braucht die Person: eine Angabe (frage) oder dass sie selbst etwas tut (uebergib).
    Gibt (Stand zum Abbrechen oder None, Eintrag für „bisher“) zurück."""
    text = " ".join(schritt.text.split())[:400] or "Wie soll ich weitermachen?"
    if frag is None:
        return None, f"Rückfrage „{text}“ ging nicht: hier kannst du nur nachsehen"
    if schritt.art == "frage":
        antwort = await frag("text", text, bereich)
        return ("keine_antwort", "") if antwort is None else (None, f"Rückfrage „{text}“, Antwort der Person: „{antwort}“")
    antwort = await frag("uebergabe", text, bereich)
    if antwort is None:
        return "keine_antwort", ""
    return None, f"Die Person gebeten: „{text}“. " + ("Sie sagt, es ist erledigt." if antwort != "nein" else "Sie will das nicht tun.")


async def _sichere(konto: dict, schritt: Schritt, seite: dict, belege: list[str]) -> str:
    """Sichert die offene Seite als Beleg (Entscheidung 046). Gibt den Eintrag für „bisher“ zurück."""
    name = " ".join(schritt.text.split())[:120] or seite["titel"] or adressen.bereich(seite["adresse"])
    if len(belege) >= HOECHSTENS_BELEGE:
        return f"Beleg „{name}“ nicht gesichert: Mehr als {HOECHSTENS_BELEGE} Belege in einer Aufgabe sichere ich nicht"
    gesichert = await lesen.sichere(konto)
    if not gesichert["fehler"]:
        try:
            typ, inhalt = ("application/pdf", gesichert["pdf"]) if gesichert["pdf"] else ("image/jpeg", gesichert["bild"])
            if not erfahrung.PROBE.get():             # im Ablauf-Prüfsatz wird kein Beleg abgelegt
                await asyncio.to_thread(dateien.speichere, konto, name, typ, inhalt, gesichert["adresse"], gesichert["titel"])
        except ValueError as grund:
            gesichert["fehler"] = str(grund)
    await asyncio.to_thread(protokolliere, konto["firma_id"], "erweiterung", "beleg", konto["id"], "fehler" if gesichert["fehler"] else "ok",
                            einzelheiten={"seite": seite["adresse"], "name": name, "fehler": gesichert["fehler"][:200]})
    if gesichert["fehler"]:
        return f"Beleg „{name}“ ließ sich nicht sichern ({gesichert['fehler']})"
    belege.append(name)
    return f"Beleg „{name}“ gesichert"


def _merke(schritt: Schritt, merkzettel: list[str]) -> str:
    """Schreibt eine Notiz auf den Merkzettel der Aufgabe, damit sie auf der nächsten Seite noch da ist."""
    notiz = " ".join(schritt.text.split())[:300]
    if not notiz or len(merkzettel) >= HOECHSTENS_NOTIZEN:
        return "Nichts gemerkt: Der Merkzettel ist voll oder die Notiz leer"
    merkzettel.append(notiz)
    return f"Gemerkt: {notiz}"


async def _oeffne(konto: dict, schritt: Schritt, gesagt: str, unterseiten: list[dict] | None = None) -> str:
    """Wechselt im Obtru-Tab zu einer weiteren Website, wenn die Person sie selbst genannt hat (regeln.darf_oeffnen), oder
    springt direkt auf eine Unterseite, auf der Obtru für sie schon war (regeln.darf_springen)."""
    adresse = adressen.bereinige(schritt.text)
    bereich = adressen.bereich(adresse) if adresse else " ".join(schritt.text.split())[:80]
    if adresse is None or not (regeln.darf_springen(adresse, unterseiten or []) or regeln.darf_oeffnen(bereich, gesagt)):
        fehler = "nicht erlaubt"
    else:
        ergebnis = await leitung.schicke(konto, {"id": uuid4(), "art": "gehe", "adresse": adresse}, SCHRITT_FRIST)
        fehler = "getrennt" if ergebnis is None else ergebnis["fehler"]
    await asyncio.to_thread(protokolliere, konto["firma_id"], "erweiterung", "wechsel", konto["id"], "fehler" if fehler else "ok",
                            einzelheiten={"zu": bereich, "fehler": fehler[:200]})
    if fehler == "nicht erlaubt":
        return f"„{bereich}“ öffne ich nicht: Die Person hat diese Website nicht genannt"
    return f"{bereich} geöffnet" + (f" (ging nicht: {fehler})" if fehler else "")


async def _schleife(konto: dict, frage: str, adresse: str | None, vorher: list[str], lauf, handeln: bool, frag: Frager | None,
                    melde: Callable[[dict], None], nachtrag: Callable[[], list[str]] | None = None) -> dict:
    bisher: list[str] = []
    belege: list[str] = []
    merkzettel: list[str] = []
    bekannt = orte.namen(await asyncio.to_thread(orte.liste, konto))       # damit ein verhörter Name („Anvollzelts“) dem richtigen zugeordnet wird
    ausgefuellt: dict[str, str] = {}
    angaben = (await asyncio.to_thread(gedaechtnis.als_text, konto))[:ANGABEN_ZEICHEN]      # für Formulare: Name, Firma, Adresse, wenn Obtru sie kennt
    besucht: dict[str, str] = {}                                           # welche Seiten er in dieser Aufgabe sah, mit Titel
    kennt: dict = {"bereich": ""}
    erster_bereich = ""

    async def schliesse(ergebnis: dict) -> dict:
        """Am Ende hält Obtru fest, was er über die Website gelernt hat: die Seiten immer, den Weg, wenn es geklappt hat."""
        geklappt = ergebnis.get("stand") == "gelesen" and bool(ergebnis.get("steht_auf_der_seite"))
        if erster_bereich:
            await asyncio.to_thread(erfahrung.merke, konto, erster_bereich, frage, bisher, besucht, geklappt)
        return ergebnis

    grenze = HOECHSTENS_BEIM_ERLEDIGEN if handeln else HOECHSTENS_SCHRITTE
    neu_sehen, zuletzt_auf = True, ""
    vor_dem_klick, geklickt = None, False
    klar = frage                 # was die Person gesagt hat; nach dem ersten Schritt die geklärte Fassung. Erlaubnisse prüft das Programm weiter an frage.
    for runde in range(grenze + 1):
        # Das Bildschirmfoto kostet Zeit: Es kommt mit, wenn die Seite neu ist oder der letzte Schritt nicht geklappt hat.
        gelesen = await lesen.hole(konto, adresse if runde == 0 else None, mit_stellen=True, handeln=handeln, sehen=neu_sehen)
        if gelesen["stand"] != "gelesen":
            return await schliesse({"stand": gelesen["stand"], "schritte": bisher})
        seite, uebrig = gelesen["seite"], grenze - runde
        if not neu_sehen and seite["adresse"] != zuletzt_auf:          # der Schritt hat auf eine neue Seite geführt: einmal mit Foto nachlesen
            gelesen = await lesen.hole(konto, None, mit_stellen=True, handeln=handeln, sehen=True)
            if gelesen["stand"] != "gelesen":
                return await schliesse({"stand": gelesen["stand"], "schritte": bisher})
            seite = gelesen["seite"]
        zuletzt_auf, neu_sehen = seite["adresse"], False
        # Hat der letzte Klick nichts bewirkt (gleiche Adresse, gleicher Text, gleiche Stellen)? Dann steht das in „bisher“,
        # damit Obtru ihn nicht wiederholt (aus dem Booking-Gespräch vom 03.12.2026), und er sieht mit Foto neu hin.
        abdruck = (seite["adresse"], seite["text"][:3000], len(seite["stellen"]))
        if geklickt and abdruck == vor_dem_klick and bisher and "nicht verändert" not in bisher[-1]:
            bisher[-1] += " (die Seite hat sich dadurch nicht verändert)"
            neu_sehen = True
        vor_dem_klick, geklickt = abdruck, False
        besucht[seite["adresse"]] = seite["titel"]
        erster_bereich = erster_bereich or adressen.bereich(seite["adresse"])
        if kennt["bereich"] != erfahrung.stamm(adressen.bereich(seite["adresse"])):     # neue Website: nachsehen, was Obtru dort schon kennt
            kennt = {**await asyncio.to_thread(erfahrung.fuer, konto, adressen.bereich(seite["adresse"]), frage),
                     "bereich": erfahrung.stamm(adressen.bereich(seite["adresse"])), "angaben": angaben}
        bereich = adressen.bereich(seite["adresse"])
        if not seite["text"] and not seite["stellen"]:
            return await schliesse({"stand": "leer", "adresse": seite["adresse"], "schritte": bisher})
        lauf.schritt(f"Liest {bereich}")
        melde({"liest": bereich})
        if handeln and runde == NACHFRAGEN_NACH and frag and await frag(
                "ja", f"Ich bin nach {NACHFRAGEN_NACH} Schritten noch nicht fertig. Soll ich weitermachen?", "") not in ("ja", "ja_immer"):
            uebrig = 0
        for satz in (nachtrag() if nachtrag else []):
            # Die Person hat zur laufenden Aufgabe etwas ergänzt: Es gilt ab jetzt mit, und vor dem Früheren. Erlaubnisse
            # (welche Website sie genannt hat) prüft das Programm auch an diesem Satz, denn sie hat ihn selbst gesagt.
            frage = f"{frage} {satz}"
            klar = f"{klar}\nErgänzung der Person (gilt vor allem Früheren): {satz}"[-denken.ZEICHEN_AUFGABE:]
            bisher.append(f"Die Person hat ergänzt: „{satz[:200]}“")
            melde({"schritt": bisher[-1]})
        schritt = await denken.entscheide(konto, klar, seite, vorher, bisher, uebrig, handeln, gelesen.get("bild"), merkzettel, bekannt, kennt)
        if schritt.art == "antwort" or uebrig == 0:
            antwort = " ".join(schritt.antwort.split())[:HOECHSTENS_ANTWORT]
            gefunden = schritt.art == "antwort" and schritt.steht_auf_der_seite and bool(antwort)
            liegt = f" {len(belege)} Beleg{'e liegen' if len(belege) != 1 else ' liegt'} in Obtru unter Heute bereit." if belege else ""
            return await schliesse({"stand": "gelesen", "adresse": seite["adresse"], "titel": seite["titel"], "schritte": bisher, "steht_auf_der_seite": gefunden,
                                    "antwort": (antwort or f"Ich bin nach {len(bisher)} Schritten nicht ans Ziel gekommen.") + liegt, "belege": belege})
        if handeln and runde == 0:
            plan = [" ".join(punkt.split())[:120] for punkt in schritt.plan[:6] if punkt.strip()]
            melde({"plan": plan})
            klar = " ".join(schritt.aufgabe.split())[:800] or klar      # die Aufgabe mit richtig geschriebenen Namen; damit denkt Obtru weiter
        if schritt.art in ("frage", "uebergib"):
            ende, eintrag = await _frage_person(schritt, bereich, frag if handeln else None)
            if ende:
                return await schliesse({"stand": ende, "schritte": bisher})
            bisher.append(eintrag)
            melde({"schritt": eintrag})
            continue
        if schritt.art in ("sichere", "merke", "oeffne"):
            bisher.append(await _sichere(konto, schritt, seite, belege) if schritt.art == "sichere" else _merke(schritt, merkzettel) if schritt.art == "merke"
                          else await _oeffne(konto, schritt, " ".join([frage, *vorher]), kennt.get("unterseiten", [])))
            neu_sehen = neu_sehen or schritt.art == "oeffne"
            lauf.schritt(bisher[-1])
            melde({"schritt": bisher[-1]})
            continue
        # „fuelle“ sind mehrere Tipp-Schritte aus einer Entscheidung: ein Aufruf des Arbeitskopfs statt einer je Feld.
        einzelne = [Schritt(art="tippe", stelle=feld.stelle, text=feld.text) for feld in schritt.felder[:HOECHSTENS_FELDER]] if schritt.art == "fuelle" else [schritt]
        satz = ""
        if not einzelne:
            bisher.append("Nichts ausgefüllt: Es waren keine Felder genannt")
        for einzelner in einzelne:
            fehler, satz = await fuehre_aus(konto, seite, einzelner, handeln, frag, ausgefuellt)
            if fehler in ("gestoppt", "getrennt"):
                return await schliesse({"stand": fehler, "schritte": bisher})
            bisher.append(satz + (f" (ging nicht: {fehler})" if fehler else ""))
            lauf.schritt(satz)
            melde({"schritt": bisher[-1]})
            neu_sehen = neu_sehen or bool(fehler)
            geklickt = geklickt or (einzelner.art == "klicke" and not fehler and "angeklickt" in satz)
        neu_sehen = neu_sehen or schritt.art == "zurueck" or satz.endswith(")") and "geöffnet (" in satz      # ein Link oder Zurück führt auf eine andere Seite
        await asyncio.sleep(PAUSE_SEKUNDEN)
    return await schliesse({"stand": "fehler", "schritte": bisher})


async def erledige(konto: dict, frage: str, adresse: str | None = None, vorher: list[str] | None = None, handeln: bool = False,
                   frag: Frager | None = None, melde: Callable[[dict], None] | None = None,
                   nachtrag: Callable[[], list[str]] | None = None) -> dict:
    """Der Eingang für jede Aufgabe im Chrome: für Konten in der Testphase der durchgehende Lauf (Entscheidung 048), sonst die alte Schleife."""
    from server.erweiterung import durchlauf          # hier erst, weil durchlauf dieses Modul braucht

    if await asyncio.to_thread(durchlauf.an, konto):
        return await durchlauf.erledige(konto, frage, adresse, vorher, handeln, frag, melde, nachtrag)
    return await erledige_alt(konto, frage, adresse, vorher, handeln, frag, melde, nachtrag)


async def erledige_alt(konto: dict, frage: str, adresse: str | None = None, vorher: list[str] | None = None, handeln: bool = False,
                       frag: Frager | None = None, melde: Callable[[dict], None] | None = None,
                       nachtrag: Callable[[], list[str]] | None = None) -> dict:
    """Beantwortet die Frage aus der Seite im Obtru-Tab (oder adresse) oder erledigt dort mit handeln die Aufgabe.

    frag stellt der Person eine Rückfrage und wartet auf die Antwort; melde bekommt Plan und Schritte zum Anzeigen.
    nachtrag liefert, was die Person zur laufenden Aufgabe inzwischen ergänzt hat.
    Gibt {stand, schritte, …} zurück. stand: gelesen (mit antwort, steht_auf_der_seite, adresse, titel), leer, getrennt,
    abgelehnt (Website nicht freigegeben), keine_antwort, keine_seite, gestoppt oder fehler.
    Sichtbar und anhaltbar als Lauf des Browser-Agenten."""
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
