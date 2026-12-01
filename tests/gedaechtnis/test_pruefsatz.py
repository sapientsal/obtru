import asyncio
from datetime import datetime

import pytest

from server.gedaechtnis import ablage, lernen, pruefsatz
from server.gedaechtnis.lernen import Aenderung
from server.kern import protokoll

JETZT = datetime(2026, 12, 1, 12, 0, tzinfo=ablage.ORT)
VERBRAUCH = {"modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 900, "ausgabe": 80, "cache_gelesen": 0}


def test_die_faelle_sind_vollstaendig():
    faelle = pruefsatz.faelle()
    assert len(faelle) >= 12 and {f["kategorie"] for f in faelle} == set(pruefsatz.KATEGORIEN) and len({f["name"] for f in faelle}) == len(faelle)
    for fall in faelle:
        assert fall["frage"].strip() and fall["erwartet"].strip() and fall["gespraech"] and all(g["mensch"] and g["vor_tagen"] > 0 for g in fall["gespraech"])
    assert pruefsatz.setze_daten_ein("Seit dem {vor_33} und {vor_1}, {vor_x}.", JETZT) == "Seit dem 29.10.2026 und 30.11.2026, {vor_x}."


def test_merker_folgt_den_regeln_der_ablage():
    merker, alt, neu = pruefsatz.Merker(), JETZT.replace(month=8), JETZT.replace(day=20, month=11)
    merker.wende_an([Aenderung(aktion="neu", bereich="ich", art="person", text="Dein Büro ist in Hannover."),
                     Aenderung(aktion="neu", bereich="ich", art="vorhaben", text="Du bereitest die Messe vor."),
                     Aenderung(aktion="neu", bereich="firma", art="quatsch", text="Angebote gibt die Geschäftsführung frei."),
                     Aenderung(aktion="neu", bereich="ich", art="stil", text="  ")], alt)
    assert [e["id"] for e in merker.gilt()] == ["e1", "e2", "e3"] and merker.gilt()[2]["art"] == "sonstiges" and merker.bisher()[0]["seit"] == "2026-08-01"
    merker.wende_an([Aenderung(aktion="aendern", id="e1", bereich="ich", art="arbeitsweise", text="Dein Büro ist in Göttingen."),
                     Aenderung(aktion="beenden", id="e2", bereich="ich", art="vorhaben", text=""),
                     Aenderung(aktion="aendern", id="e3", bereich="firma", art="regel", text="Firmenwissen ändert das Lernen nie."),
                     Aenderung(aktion="bestaetigen", id="gibt-es-nicht", bereich="ich", art="stil", text="")], neu)
    assert [(e["text"], e["art"]) for e in merker.gilt()] == [("Angebote gibt die Geschäftsführung frei.", "sonstiges"), ("Dein Büro ist in Göttingen.", "arbeitsweise")]
    merker.wende_an([Aenderung(aktion="aendern", id="e3", bereich="firma", art="regel", text="Angebote gibt der Vertrieb frei.", herkunft="gesagt"),
                     Aenderung(aktion="loeschen", id="e3", bereich="firma", art="regel", text="", herkunft="gesagt")], neu)
    assert merker.gilt()[-1]["text"] == "Angebote gibt der Vertrieb frei." and merker.gilt()[-1]["art"] == "regel" and len(merker.gilt()) == 2   # ausdrücklich gesagt: Firmenwissen ändert sich
    merker.wende_an([Aenderung(aktion="aendern", id=merker.gilt()[-1]["id"], bereich="firma", art="regel", text="Angebote gibt die Geschäftsführung frei.", herkunft="gesagt")], neu)
    text = merker.als_text()
    assert "Dein Büro ist in Göttingen. (seit 20.11.2026, Gespräch vom 20.11.2026)" in text and "Über die Firma" in text
    assert "Früher, gilt nicht mehr" in text and "- Dein Büro ist in Hannover. (galt bis 20.11.2026)" in text and "- Du bereitest die Messe vor. (galt bis 20.11.2026)" in text
    merker.wende_an([Aenderung(aktion="loeschen", id=next(e["id"] for e in merker.gilt() if e["bereich"] == "ich"), bereich="ich", art="person", text="")], neu)
    assert [e["bereich"] for e in merker.gilt()] == ["firma"]


@pytest.fixture
def modelle(monkeypatch):
    """Arbeitskopf (lernt und urteilt) und Gesprächskopf, nachgestellt."""
    gesehen = {"lernen": [], "fragen": [], "urteil": None}

    async def arbeite(auftrag, daten, form):
        if form is pruefsatz.Urteile:
            gesehen["urteil"] = daten
            return form(urteile=[pruefsatz.Urteil(nr=f["nr"], richtig="Kassel" not in f["erwartet"], grund="passt") for f in daten]), VERBRAUCH
        gesehen["lernen"].append(daten)
        if "kaputt" in daten["gespraech"][0]["text"]:
            raise RuntimeError("Modell nicht erreichbar")
        return form(aenderungen=[Aenderung(aktion="neu", bereich="ich", art="sonstiges", text=daten["gespraech"][0]["text"][:80])]), VERBRAUCH

    class Kopf:
        async def antworte(self, anweisung, verlauf, zaehler=None):
            gesehen["fragen"].append((anweisung, verlauf[0]["content"]))
            zaehler.update(modell="claude-haiku-5-5", eingabe=500, ausgabe=30, cache_gelesen=0, geschaetzt=False)
            for stueck in ("Das  weiß ", "ich."):
                yield stueck

    monkeypatch.setattr(pruefsatz.anbieter, "arbeite", arbeite)
    monkeypatch.setattr(pruefsatz.anbieter, "baue_denker", lambda name: Kopf())
    monkeypatch.setattr(pruefsatz, "_auftrag_fuer", lambda name, wissen: f"ANWEISUNG für {name}\n{wissen}")
    return gesehen


async def test_ganzer_lauf_zaehlt_je_gruppe_und_die_kosten(modelle, monkeypatch):
    faelle = pruefsatz.faelle()
    monkeypatch.setattr(pruefsatz, "faelle", lambda: [*faelle, {"name": "Panne", "kategorie": "abruf", "frage": "x", "erwartet": "y",
                                                               "gespraech": [{"vor_tagen": 1, "mensch": ["kaputt"]}]}])
    ergebnis = await pruefsatz.pruefe_alle(JETZT)
    gespraeche = sum(len(f["gespraech"]) for f in faelle)
    assert ergebnis["anzahl"] == len(faelle) + 1 and ergebnis["ki_aufrufe"] == gespraeche + len(faelle) + 1 and ergebnis["kosten_mikro"] > 0
    kassel = next(f for f in ergebnis["faelle"] if "Kassel" in f["erwartet"] and f["kategorie"] == "verknuepfen")
    panne = ergebnis["faelle"][-1]
    assert not kassel["richtig"] and not panne["richtig"] and "nicht erreichbar" in panne["grund"] and ergebnis["bestanden"] == len(faelle) - 1
    assert ergebnis["je_kategorie"]["verknuepfen"] == {"name": "Verknüpfen", "bestanden": 1, "anzahl": 2} and ergebnis["je_kategorie"]["abruf"]["anzahl"] == 4
    assert kassel["antwort"] == "Das weiß ich." and len(kassel["gedaechtnis"]) == 2                              # zwei Gespräche, zwei Einträge
    anweisung, frage = next(f for f in modelle["fragen"] if "Kassel" not in f[1] and "montags" in f[1])
    assert anweisung.startswith("ANWEISUNG für Alex\nHeute ist der 01.12.2026.") and "(seit 29.10.2026, Gespräch vom 29.10.2026)" in anweisung
    zeit = next(f for f in modelle["urteil"] if "montags" in f["frage"])
    assert zeit["erwartet"].startswith("Seit dem 29.10.2026") and set(zeit) == {"nr", "gesagt", "frage", "erwartet", "nicht", "antwort"} and zeit["gesagt"][0].startswith("29.10.2026: Merk dir")
    zweites = next(d for d in modelle["lernen"] if d["bisheriges_gedaechtnis"] and "Göttingen" in d["gespraech"][0]["text"])
    assert zweites["bisheriges_gedaechtnis"][0]["seit"] == "2026-08-03"                                           # das ältere Gespräch kam zuerst


async def test_start_im_hintergrund_bucht_und_haelt_fest(personen, modelle, monkeypatch):
    chef = personen["nord_inhaber"]
    monkeypatch.setattr(pruefsatz, "_stand", {"laeuft": False, "seit": None, "ergebnis": None})
    assert pruefsatz.starte(chef) and not pruefsatz.starte(chef) and pruefsatz.stand()["laeuft"]
    for _ in range(300):
        if not pruefsatz.stand()["laeuft"]:
            break
        await asyncio.sleep(0.02)
    stand = pruefsatz.stand()
    assert stand["ergebnis"]["anzahl"] == len(pruefsatz.faelle()) and stand["ergebnis"]["am"]
    eintrag = (await asyncio.to_thread(protokoll.lies, chef))[0]
    assert eintrag["aktion"] == "pruefsatz" and eintrag["kosten_mikro"] > 0 and eintrag["einzelheiten"]["je_kategorie"]["verknuepfen"] == "1/2"
    assert eintrag["einzelheiten"]["nicht_bestanden"] == ["Zwei Gespräche über denselben Partner"]
    assert lernen.AUFTRAG                                                                                          # derselbe Auftrag wie im Betrieb
