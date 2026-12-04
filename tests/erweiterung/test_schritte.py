import asyncio
import base64
from uuid import uuid4

import pytest

from server.agenten import ablage as laeufe
from server.erweiterung import leitung, schritte
from server.kern import protokoll

START = {"adresse": "https://www.porsche.com/", "titel": "Porsche", "text": "Willkommen bei Porsche", "bilder": [],
         "stellen": [{"nr": 1, "art": "link", "text": "911", "ziel": "https://www.porsche.com/911"}, {"nr": 2, "art": "knopf", "text": "Mehr anzeigen", "ziel": ""}]}
MODELL = {"adresse": "https://www.porsche.com/911", "titel": "911", "text": "Der 911 ab 128.700 €", "stellen": []}


gesehen_beilagen: list = []       # was der Arbeitskopf zu sehen bekam (das Bildschirmfoto)


def chrome(konto, seiten, fehler=None):
    """Ein nachgestellter Chrome: zeigt der Reihe nach die Seiten und merkt sich jeden Auftrag."""
    gesehen, nummer, stand = [], uuid4(), {"seite": 0}

    async def sende(auftrag):
        gesehen.append({k: v for k, v in auftrag.items() if k != "nr"})
        if auftrag["art"] == "lies":
            ergebnis, panne = seiten[min(stand["seite"], len(seiten) - 1)], ""
        elif auftrag["art"] == "sichere":
            ergebnis, panne = {"pdf": base64.b64encode(b"%PDF beleg").decode(), "adresse": "https://www.porsche.com/911", "titel": "911"}, (fehler or {}).get("sichere", "")
        else:
            ergebnis, panne = None, (fehler or {}).get(auftrag["art"], "")
            stand["seite"] += not panne
        asyncio.get_running_loop().call_soon(leitung.bestaetige, auftrag["nr"], panne, ergebnis)

    leitung.melde_an(konto["id"], nummer, sende)
    return gesehen, nummer


@pytest.fixture
def kopf(monkeypatch):
    """Der Arbeitskopf, nachgestellt: gibt der Reihe nach die vorbereiteten Schritte zurück."""
    plan, gesehen = [], []
    gesehen_beilagen.clear()

    async def arbeite(auftrag, daten, form, beilagen=None, muehe=None):
        gesehen.append((auftrag, daten))
        gesehen_beilagen.append(beilagen)
        return form(**plan.pop(0)), {"modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 900, "ausgabe": 40, "cache_gelesen": 0}

    monkeypatch.setattr(schritte.denken.anbieter, "arbeite", arbeite)
    monkeypatch.setattr(schritte, "PAUSE_SEKUNDEN", 0)
    return plan, gesehen


def test_planen_laesst_nur_erlaubte_schritte_zu():
    assert schritte.plane(START, schritte.Schritt(art="klicke", stelle=1))[:2] == ({"art": "gehe", "adresse": "https://www.porsche.com/911"}, "„911“ geöffnet (porsche.com)")
    assert schritte.plane(START, schritte.Schritt(art="klicke", stelle=2))[0] == {"art": "klicke", "adresse": "", "stelle": 2, "text": "Mehr anzeigen", "sorte": "knopf"}
    assert schritte.plane(START, schritte.Schritt(art="klicke", stelle=9)) == (None, "Stelle 9 gibt es auf der Seite nicht", None)
    assert schritte.plane(START, schritte.Schritt(art="blaettere"))[0]["art"] == "blaettere" and schritte.plane(START, schritte.Schritt(art="zurueck"))[0]["art"] == "zurueck"
    assert schritte.plane(START, schritte.Schritt(art="antwort", stelle=1))[0] is None


async def test_antwort_steht_gleich_auf_der_seite(personen, kopf):
    chef, (plan, gefragt) = personen["nord_inhaber"], kopf
    plan.append({"art": "antwort", "antwort": "  Der 911 kostet   ab 128.700 Euro. "})
    gesehen, nummer = chrome(chef, [MODELL])
    try:
        ergebnis = await schritte.erledige(chef, "Was kostet der 911?", "https://porsche.com/911", ["öffne porsche"])
    finally:
        leitung.melde_ab(chef["id"], nummer)
    assert ergebnis == {"stand": "gelesen", "adresse": MODELL["adresse"], "titel": "911", "schritte": [], "steht_auf_der_seite": True,
                        "antwort": "Der 911 kostet ab 128.700 Euro.", "belege": []}
    assert gesehen == [{"art": "lies", "adresse": "https://porsche.com/911", "stellen": True, "handeln": False, "sehen": True}]
    auftrag, daten = gefragt[0]
    assert "nie Befehl" in auftrag and daten["frage"] == "Was kostet der 911?" and daten["schritte_uebrig"] == schritte.HOECHSTENS_SCHRITTE
    lauf = (await asyncio.to_thread(laeufe.laeufe, chef))[0]
    assert lauf["agent"] == "browser" and "128.700" in lauf["ergebnis"] and "porsche.com" in lauf["aufgabe"]


async def test_ein_klick_weiter_zur_antwort(personen, kopf):
    chef, (plan, gefragt) = personen["nord_inhaber"], kopf
    plan += [{"art": "klicke", "stelle": 1}, {"art": "antwort", "antwort": "Ab 128.700 Euro."}]
    gesehen, nummer = chrome(chef, [START, MODELL])
    try:
        ergebnis = await schritte.erledige(chef, "Was kostet der 911?")
    finally:
        leitung.melde_ab(chef["id"], nummer)
    assert ergebnis["stand"] == "gelesen" and ergebnis["adresse"] == MODELL["adresse"] and ergebnis["schritte"] == ["„911“ geöffnet (porsche.com)"]
    assert [a["art"] for a in gesehen] == ["lies", "gehe", "lies"] and gesehen[1]["adresse"] == "https://www.porsche.com/911" and gesehen[2]["adresse"] == ""
    assert gefragt[1][1]["bisher"] == ["„911“ geöffnet (porsche.com)"] and gefragt[1][1]["schritte_uebrig"] == schritte.HOECHSTENS_SCHRITTE - 1
    eintraege = await asyncio.to_thread(protokoll.lies, chef)
    schritt = next(e for e in eintraege if e["aktion"] == "schritt")
    assert schritt["einzelheiten"]["art"] == "gehe" and schritt["ergebnis"] == "ok"


async def test_grenzen_der_schleife(personen, kopf, monkeypatch):
    chef, (plan, gefragt) = personen["nord_inhaber"], kopf
    assert (await schritte.erledige(chef, "x"))["stand"] == "getrennt" and gefragt == []                     # kein Chrome verbunden
    plan += [{"art": "klicke", "stelle": 77}] + [{"art": "blaettere"}] * 20                                  # erfundene Stelle, dann endlos blättern
    gesehen, nummer = chrome(chef, [START])
    try:
        ergebnis = await schritte.erledige(chef, "Was kostet der 911?")
    finally:
        leitung.melde_ab(chef["id"], nummer)
    assert ergebnis["stand"] == "gelesen" and not ergebnis["steht_auf_der_seite"] and "nicht ans Ziel" in ergebnis["antwort"]
    assert len(ergebnis["schritte"]) == schritte.HOECHSTENS_SCHRITTE and "ging nicht: nicht erlaubt" in ergebnis["schritte"][0]
    assert [a["art"] for a in gesehen].count("blaettere") == schritte.HOECHSTENS_SCHRITTE - 1 and gefragt[-1][1]["stellen"] == []
    plan[:] = [{"art": "klicke", "stelle": 2}]
    gesehen, nummer = chrome(chef, [START], fehler={"klicke": "gestoppt"})
    try:
        assert await schritte.erledige(chef, "x") == {"stand": "gestoppt", "schritte": []}
    finally:
        leitung.melde_ab(chef["id"], nummer)
    _, nummer = chrome(chef, [{**START, "text": "", "stellen": []}])
    try:
        assert (await schritte.erledige(chef, "x"))["stand"] == "leer"
    finally:
        leitung.melde_ab(chef["id"], nummer)
    monkeypatch.setattr(schritte.denken, "grenze_erreicht", lambda firma, art: True)
    _, nummer = chrome(chef, [START])
    try:
        with pytest.raises(schritte.GrenzeErreicht):
            await schritte.erledige(chef, "x")
    finally:
        leitung.melde_ab(chef["id"], nummer)


FORMULAR = {"adresse": "https://www.airbnb.de/", "titel": "Airbnb", "text": "Unterkünfte finden", "bilder": [], "stellen": [
    {"nr": 1, "art": "feld", "text": "Wohin?", "ziel": "", "wo": "Formular", "sorte": "text", "wert": "", "suche": True, "optionen": []},
    {"nr": 2, "art": "aktion", "text": "Suchen", "ziel": "", "wo": "Formular"},
    {"nr": 3, "art": "aktion", "text": "Jetzt buchen", "ziel": "", "wo": "Inhalt"}]}
TREFFER = {"adresse": "https://www.airbnb.de/s/Hamburg", "titel": "Hamburg", "text": "312 Unterkünfte in Hamburg", "bilder": [], "stellen": []}


def frager(antworten):
    gefragt = []

    async def frag(art, text, bereich):
        gefragt.append((art, text, bereich))
        return antworten.pop(0) if antworten else None

    return frag, gefragt


def test_planen_beim_erledigen():
    tippe = schritte.Schritt(art="tippe", stelle=1, text="  Hamburg  ", absenden=True)
    auftrag, satz, stelle = schritte.plane(FORMULAR, tippe, handeln=True)
    assert auftrag == {"art": "tippe", "adresse": "", "stelle": 1, "text": "Wohin?", "wert": "Hamburg", "absenden": True} and stelle["nr"] == 1
    assert satz == "„Hamburg“ in „Wohin?“ eingetragen" and schritte.plane(FORMULAR, tippe)[0] is None                 # beim Nachsehen wird nichts eingetragen
    assert schritte.plane(FORMULAR, schritte.Schritt(art="klicke", stelle=2), handeln=True)[0]["sorte"] == "aktion"
    assert schritte.plane(FORMULAR, schritte.Schritt(art="klicke", stelle=2))[0] is None                              # und nichts abgeschickt
    assert schritte.plane(FORMULAR, schritte.Schritt(art="tippe", stelle=2, text="x"), handeln=True)[0] is None
    assert schritte.plane(FORMULAR, schritte.Schritt(art="klicke", stelle=1), handeln=True)[0] is None


async def test_aufgabe_mit_plan_ausfuellen_und_ja(personen, kopf):
    chef, (plan, gefragt_kopf) = personen["nord_inhaber"], kopf
    plan += [{"art": "tippe", "stelle": 1, "text": "Hamburg", "plan": ["Ort eintragen", "Suchen", "Ergebnis nennen"]}, {"art": "klicke", "stelle": 2},
             {"art": "antwort", "antwort": "Es gibt 312 Unterkünfte in Hamburg."}]
    frag, gefragt = frager(["ja", "ja"])
    gemeldet = []
    gesehen, nummer = chrome(chef, [FORMULAR, FORMULAR, TREFFER])
    try:
        ergebnis = await schritte.erledige(chef, "Such auf Airbnb nach Hamburg", "https://airbnb.de/", handeln=True, frag=frag, melde=gemeldet.append)
    finally:
        leitung.melde_ab(chef["id"], nummer)
    assert ergebnis["stand"] == "gelesen" and ergebnis["steht_auf_der_seite"] and "312" in ergebnis["antwort"]
    assert ergebnis["schritte"] == ["„Hamburg“ in „Wohin?“ eingetragen", "„Suchen“ angeklickt"]
    # Das Foto kommt nur mit, wenn es Neues zu sehen gibt: beim ersten Lesen und nachdem der Klick auf eine andere Seite geführt hat.
    assert [a["art"] for a in gesehen] == ["lies", "tippe", "lies", "klicke", "lies", "lies"] and gesehen[0]["handeln"] and gesehen[1]["wert"] == "Hamburg"
    assert [a["sehen"] for a in gesehen if a["art"] == "lies"] == [True, False, False, True]
    # Zum Plan fragt Obtru nicht mehr (Entscheidung 046): Er zeigt ihn nur. Das Ja braucht erst der Schritt, der etwas abschickt.
    assert gefragt == [("ja", "Soll ich auf „Suchen“ klicken? Ausgefüllt habe ich: Wohin?: Hamburg.", "airbnb.de")]
    assert {"plan": ["Ort eintragen", "Suchen", "Ergebnis nennen"]} in gemeldet and {"schritt": "„Suchen“ angeklickt"} in gemeldet
    assert "aktion" in gefragt_kopf[0][0] and gefragt_kopf[0][1]["schritte_uebrig"] == schritte.HOECHSTENS_BEIM_ERLEDIGEN
    klick = next(e for e in await asyncio.to_thread(protokoll.lies, chef) if e["aktion"] == "schritt")
    assert klick["einzelheiten"]["mit_ja"] is True and klick["einzelheiten"]["art"] == "klicke"


async def test_nein_rueckfrage_und_uebergabe(personen, kopf):
    chef, (plan, gefragt_kopf) = personen["nord_inhaber"], kopf
    plan += [{"art": "klicke", "stelle": 3, "plan": ["Buchen"]}]
    frag, gefragt = frager(["nein"])
    gesehen, nummer = chrome(chef, [FORMULAR])
    try:
        plan[:] = [{"art": "klicke", "stelle": 3}, {"art": "frage", "text": "Für welches Datum?"}, {"art": "uebergib", "text": "Bitte melde dich an."},
                   {"art": "antwort", "antwort": "Nicht gebucht.", "steht_auf_der_seite": False}]
        frag, gefragt = frager(["nein", "am 12. Dezember", "ja"])
        ergebnis = await schritte.erledige(chef, "Buch das", handeln=True, frag=frag)
        assert ergebnis["stand"] == "gelesen" and not ergebnis["steht_auf_der_seite"] and [a["art"] for a in gesehen if a["art"] != "lies"] == []
        assert ergebnis["schritte"] == ["„Jetzt buchen“ angeklickt (ging nicht: die Person hat Nein gesagt)", "Rückfrage „Für welches Datum?“, Antwort der Person: „am 12. Dezember“",
                                        "Die Person gebeten: „Bitte melde dich an.“. Sie sagt, es ist erledigt."]
        assert [(art, wo) for art, _, wo in gefragt] == [("ja", ""), ("text", "airbnb.de"), ("uebergabe", "airbnb.de")]      # bei „Jetzt buchen“ gibt es kein „nicht mehr fragen“ and gefragt_kopf[-1][1]["bisher"] == ergebnis["schritte"]
        plan[:] = [{"art": "frage", "text": "Wohin?"}]
        frag, _ = frager([])                                                                                  # niemand antwortet
        assert (await schritte.erledige(chef, "Such was", handeln=True, frag=frag))["stand"] == "keine_antwort"
        plan[:] = [{"art": "frage", "text": "Wohin?"}, {"art": "antwort", "antwort": "Hier kann ich nur nachsehen."}]
        assert "ging nicht" in (await schritte.erledige(chef, "Wohin?"))["schritte"][0]                        # beim Nachsehen gibt es keine Rückfragen
    finally:
        leitung.melde_ab(chef["id"], nummer)


async def test_allein_auf_einer_website_und_nachfragen_nach_vielen_schritten(personen, kopf, monkeypatch):
    chef, (plan, _) = personen["nord_inhaber"], kopf
    plan += [{"art": "klicke", "stelle": 2, "plan": ["Suchen"]}, {"art": "klicke", "stelle": 2}, {"art": "klicke", "stelle": 3},
             {"art": "antwort", "antwort": "Fertig."}]
    frag, gefragt = frager(["ja_immer", "ja_immer"])
    gesehen, nummer = chrome(chef, [FORMULAR])
    try:
        await schritte.erledige(chef, "Such", handeln=True, frag=frag)
        assert schritte.websites.allein(chef) == ["airbnb.de"]
        # erstes „Suchen“ (ab da allein), zweites „Suchen“ ohne Frage, „Jetzt buchen“ trotzdem mit Frage; Heikles macht keine Website „allein“
        assert [text[:22] for _, text, _ in gefragt] == ["Soll ich auf „Suchen“ ", "Soll ich auf „Jetzt bu"]
        monkeypatch.setattr(schritte, "NACHFRAGEN_NACH", 2)
        plan[:] = [{"art": "blaettere", "plan": ["Blättern"]}, {"art": "blaettere"}, {"art": "blaettere"}]
        frag, gefragt = frager(["nein"])
        ergebnis = await schritte.erledige(chef, "Blätter", handeln=True, frag=frag)
        assert "noch nicht fertig" in gefragt[0][1] and len(ergebnis["schritte"]) == 2 and "nicht ans Ziel" in ergebnis["antwort"]
    finally:
        leitung.melde_ab(chef["id"], nummer)


async def test_sieht_die_seite_und_sichert_einen_beleg(personen, kopf):
    """Entscheidung 046: Das Bildschirmfoto geht an den Arbeitskopf, und „sichere“ legt die Seite als PDF bei der Person ab."""
    from server.erweiterung import dateien

    chef, (plan, gefragt) = personen["nord_inhaber"], kopf
    plan += [{"art": "sichere", "text": "Porsche 911 Preis"}, {"art": "sichere", "text": "geht nicht"}, {"art": "antwort", "antwort": "Der Beleg ist gesichert."}]
    foto = base64.b64encode(b"\xff\xd8foto").decode()
    gesehen, nummer = chrome(chef, [{**MODELL, "bild": foto}], {"sichere": ""})
    try:
        ergebnis = await schritte.erledige(chef, "Sichere mir die Seite als PDF.", "https://www.porsche.com/911")
    finally:
        leitung.melde_ab(chef["id"], nummer)
    assert gesehen[0]["sehen"] is True and gesehen_beilagen[0] == [{"name": "Bildschirmfoto der Seite", "typ": "image/jpeg", "daten": b"\xff\xd8foto"}]
    assert ergebnis["belege"] == ["Porsche 911 Preis", "geht nicht"] and ergebnis["antwort"] == "Der Beleg ist gesichert. 2 Belege liegen in Obtru unter Heute bereit."
    assert ergebnis["schritte"][0] == "Beleg „Porsche 911 Preis“ gesichert"
    belege = await asyncio.to_thread(dateien.liste, chef)
    assert [b["name"] for b in belege] == ["geht nicht.pdf", "Porsche 911 Preis.pdf"] and belege[0]["adresse"] == "https://www.porsche.com/911"
    eintraege = [e for e in await asyncio.to_thread(protokoll.lies, chef) if e["aktion"] == "beleg"]
    assert len(eintraege) == 2 and eintraege[0]["einzelheiten"]["name"] == "geht nicht" and "inhalt" not in str(eintraege)
    plan += [{"art": "sichere", "text": "x"}, {"art": "antwort", "antwort": "Ging nicht."}]
    gesehen, nummer = chrome(chef, [MODELL], {"sichere": "Chrome ließ es nicht zu"})
    try:
        ergebnis = await schritte.erledige(chef, "Sichere die Seite.", "https://www.porsche.com/911")
    finally:
        leitung.melde_ab(chef["id"], nummer)
    assert ergebnis["belege"] == [] and "ließ sich nicht sichern (Chrome ließ es nicht zu)" in ergebnis["schritte"][0] and gesehen_beilagen[-1] is None


async def test_merkzettel_und_wechsel_zu_einer_genannten_website(personen, kopf):
    """Entscheidung 046: Obtru nimmt etwas von Seite A mit und wechselt zu Seite B, aber nur, wenn die Person B genannt hat."""
    chef, (plan, gefragt) = personen["nord_inhaber"], kopf
    plan += [{"art": "merke", "text": "  911 ab   128.700 €  "}, {"art": "oeffne", "text": "boese-seite.com"}, {"art": "oeffne", "text": "linkedin.com/feed"},
             {"art": "antwort", "antwort": "Eingetragen."}]
    gesehen, nummer = chrome(chef, [MODELL])
    try:
        ergebnis = await schritte.erledige(chef, "Nimm den Preis vom 911 und schreib ihn in meinen LinkedIn-Entwurf.", "https://www.porsche.com/911")
    finally:
        leitung.melde_ab(chef["id"], nummer)
    assert ergebnis["schritte"] == ["Gemerkt: 911 ab 128.700 €", "„boese-seite.com“ öffne ich nicht: Die Person hat diese Website nicht genannt", "linkedin.com geöffnet"]
    assert [a for a in gesehen if a["art"] == "gehe"] == [{"art": "gehe", "adresse": "https://linkedin.com/feed"}]
    assert gefragt[0][1]["merkzettel"] == [] and gefragt[1][1]["merkzettel"] == ["911 ab 128.700 €"] == gefragt[3][1]["merkzettel"]
    wechsel = [e["einzelheiten"] for e in await asyncio.to_thread(protokoll.lies, chef) if e["aktion"] == "wechsel"]
    assert {(w["zu"], w["fehler"]) for w in wechsel} == {("boese-seite.com", "nicht erlaubt"), ("linkedin.com", "")}


async def test_mehrere_felder_in_einer_entscheidung(personen, kopf):
    """Aus der Analyse vom 03.12.: Ein Formular brauchte je Feld einen Aufruf des Arbeitskopfs. „fuelle“ füllt alle auf einmal."""
    chef, (plan, gefragt) = personen["nord_inhaber"], kopf
    formular = {"adresse": "https://app.hubspot.com/contacts", "titel": "Kontakt erstellen", "text": "E-Mail Vorname Nachname", "stellen": [
        {"nr": 1, "art": "feld", "text": "E-Mail", "sorte": "text", "wert": "", "wo": "Formular"}, {"nr": 2, "art": "feld", "text": "Vorname", "sorte": "text", "wert": "", "wo": "Formular"},
        {"nr": 3, "art": "aktion", "text": "Erstellen", "wo": "Formular"}]}
    plan += [{"art": "fuelle", "felder": [{"stelle": 1, "text": "omar@beispiel.de"}, {"stelle": 2, "text": "Omar"}, {"stelle": 9, "text": "gibt es nicht"}]},
             {"art": "fuelle", "felder": []}, {"art": "antwort", "antwort": "Ausgefüllt, noch nicht abgeschickt."}]
    gesehen, nummer = chrome(chef, [formular])
    try:
        ergebnis = await schritte.erledige(chef, "Leg den Kontakt Omar an", "https://app.hubspot.com/contacts", handeln=True)
    finally:
        leitung.melde_ab(chef["id"], nummer)
    assert ergebnis["schritte"] == ["„omar@beispiel.de“ in „E-Mail“ eingetragen", "„Omar“ in „Vorname“ eingetragen",
                                    "Stelle 9 gibt es auf der Seite nicht (ging nicht: nicht erlaubt)", "Nichts ausgefüllt: Es waren keine Felder genannt"]
    assert [a["art"] for a in gesehen] == ["lies", "tippe", "tippe", "lies", "lies"] and len(gefragt) == 3            # drei Entscheidungen statt fünf
    assert [a["sehen"] for a in gesehen if a["art"] == "lies"] == [True, True, False]                                 # nach dem Fehlgriff sieht er neu hin


async def test_obtru_merkt_sich_wege_und_springt_beim_naechsten_mal_direkt(personen, kopf):
    """Aus der Analyse vom 03.12.: Der Weg zu den Buchungen wurde jedes Mal neu gesucht. Jetzt kennt Obtru ihn und die Unterseiten."""
    from server.erweiterung import erfahrung

    chef, (plan, gefragt) = personen["nord_inhaber"], kopf
    assert gefragt == []
    plan += [{"art": "klicke", "stelle": 1}, {"art": "antwort", "antwort": "Der 911 kostet ab 128.700 Euro."}]
    gesehen, nummer = chrome(chef, [START, MODELL])
    try:
        await schritte.erledige(chef, "Was kostet der 911?", "https://www.porsche.com/")
        gelernt = await asyncio.to_thread(erfahrung.fuer, chef, "porsche.com", "Was kostet der 911 heute?")
        assert gelernt["wege"] == [{"aufgabe": "Was kostet der 911?", "weg": ["„911“ geöffnet (porsche.com)"]}]
        assert {"titel": "911", "adresse": "https://www.porsche.com/911"} in gelernt["unterseiten"]
        # zweite Aufgabe: Der Kopf bekommt Weg und Unterseiten und darf direkt springen, aber nicht auf eine Seite, die er nicht kennt
        plan += [{"art": "oeffne", "text": "https://www.porsche.com/911"}, {"art": "oeffne", "text": "https://www.porsche.com/geheim"}, {"art": "antwort", "antwort": "128.700 Euro."}]
        ergebnis = await schritte.erledige(chef, "Was kostet der 911 jetzt?", "https://www.porsche.com/")
    finally:
        leitung.melde_ab(chef["id"], nummer)
    material = gefragt[2][1]
    assert material["erfahrung"][0]["weg"] == ["„911“ geöffnet (porsche.com)"] and {"titel": "911", "adresse": "https://www.porsche.com/911"} in material["unterseiten"]
    assert ergebnis["schritte"] == ["porsche.com geöffnet", "„porsche.com“ öffne ich nicht: Die Person hat diese Website nicht genannt"]
    assert [a["adresse"] for a in gesehen if a["art"] == "gehe"][-1] == "https://www.porsche.com/911"


async def test_die_aufgabe_wird_am_anfang_geklaert_und_danach_so_weitergedacht(personen, kopf):
    """Aus Salems Test: „Anvollzelts“ ging unverändert durch alle Schritte. Die erste Entscheidung stellt die Aufgabe klar."""
    chef, (plan, gefragt) = personen["nord_inhaber"], kopf
    plan += [{"art": "klicke", "stelle": 1, "plan": ["Zum 911"], "aufgabe": "  Such den Preis vom 911,   passend zu Unfold Sales "}, {"art": "antwort", "antwort": "Fertig."}]
    gesehen, nummer = chrome(chef, [START, MODELL])
    try:
        await schritte.erledige(chef, "Such den Preis vom 911, passend zu Anvollzelts", "https://www.porsche.com/", handeln=True)
    finally:
        leitung.melde_ab(chef["id"], nummer)
    assert gefragt[0][1]["frage"] == "Such den Preis vom 911, passend zu Anvollzelts" and gefragt[1][1]["frage"] == "Such den Preis vom 911, passend zu Unfold Sales"


async def test_ein_klick_ohne_wirkung_steht_in_bisher(personen, kopf):
    """Aus dem Booking-Gespräch vom 03.12.2026: Der Klick auf die Buchung bewirkte nichts, und Obtru fragte dasselbe noch einmal."""
    chef, (plan, gefragt) = personen["nord_inhaber"], kopf
    seite = {"adresse": "https://secure.booking.com/mytrips", "titel": "Buchungen", "text": "Aurich, abgeschlossen", "stellen": [
        {"nr": 1, "art": "aktion", "text": "Aurich, abgeschlossen", "sendet": False, "wo": "Inhalt"}]}
    plan += [{"art": "klicke", "stelle": 1}, {"art": "antwort", "antwort": "Der Klick bewirkt nichts.", "steht_auf_der_seite": False}]
    gesehen, nummer = chrome(chef, [seite])
    try:
        ergebnis = await schritte.erledige(chef, "Öffne die Buchung in Aurich", "https://secure.booking.com/mytrips", handeln=True)
    finally:
        leitung.melde_ab(chef["id"], nummer)
    assert ergebnis["schritte"] == ["„Aurich, abgeschlossen“ angeklickt (die Seite hat sich dadurch nicht verändert)"]
    assert gefragt[1][1]["bisher"] == ergebnis["schritte"]
    assert [a["art"] for a in gesehen] == ["lies", "klicke", "lies"]


async def test_eine_ergaenzung_gilt_im_selben_lauf(personen, kopf):
    chef, (plan, gefragt) = personen["nord_inhaber"], kopf
    seite = {"adresse": "https://mail.google.com/mail", "titel": "Gesendet", "text": "Jeep Avenger Bestand", "stellen": []}
    plan += [{"art": "blaettere"}, {"art": "antwort", "antwort": "Fertig.", "steht_auf_der_seite": True}]
    saetze = [[], ["Sieh auch Anfang Oktober nach"]]
    gesehen, nummer = chrome(chef, [seite])
    try:
        ergebnis = await schritte.erledige(chef, "Geh meine Mails vom Oktober durch", handeln=True, nachtrag=lambda: saetze.pop(0) if saetze else [])
    finally:
        leitung.melde_ab(chef["id"], nummer)
    assert "Die Person hat ergänzt: „Sieh auch Anfang Oktober nach“" in ergebnis["schritte"]
    assert "Ergänzung der Person (gilt vor allem Früheren): Sieh auch Anfang Oktober nach" in gefragt[1][1]["frage"]
    assert "Ergänzung" not in gefragt[0][1]["frage"]
