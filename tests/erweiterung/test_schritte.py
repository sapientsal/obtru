import asyncio
from uuid import uuid4

import pytest

from server.agenten import ablage as laeufe
from server.erweiterung import leitung, schritte
from server.kern import protokoll

START = {"adresse": "https://www.porsche.com/", "titel": "Porsche", "text": "Willkommen bei Porsche",
         "stellen": [{"nr": 1, "art": "link", "text": "911", "ziel": "https://www.porsche.com/911"}, {"nr": 2, "art": "knopf", "text": "Mehr anzeigen", "ziel": ""}]}
MODELL = {"adresse": "https://www.porsche.com/911", "titel": "911", "text": "Der 911 ab 128.700 €", "stellen": []}


def chrome(konto, seiten, fehler=None):
    """Ein nachgestellter Chrome: zeigt der Reihe nach die Seiten und merkt sich jeden Auftrag."""
    gesehen, nummer, stand = [], uuid4(), {"seite": 0}

    async def sende(auftrag):
        gesehen.append({k: v for k, v in auftrag.items() if k != "nr"})
        if auftrag["art"] == "lies":
            ergebnis, panne = seiten[min(stand["seite"], len(seiten) - 1)], ""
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

    async def arbeite(auftrag, daten, form):
        gesehen.append((auftrag, daten))
        return form(**plan.pop(0)), {"modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 900, "ausgabe": 40, "cache_gelesen": 0}

    monkeypatch.setattr(schritte.anbieter, "arbeite", arbeite)
    monkeypatch.setattr(schritte, "PAUSE_SEKUNDEN", 0)
    return plan, gesehen


def test_planen_laesst_nur_erlaubte_schritte_zu():
    assert schritte.plane(START, schritte.Schritt(art="klicke", stelle=1)) == ({"art": "gehe", "adresse": "https://www.porsche.com/911"}, "„911“ geöffnet (porsche.com)")
    assert schritte.plane(START, schritte.Schritt(art="klicke", stelle=2))[0] == {"art": "klicke", "adresse": "", "stelle": 2, "text": "Mehr anzeigen"}
    assert schritte.plane(START, schritte.Schritt(art="klicke", stelle=9)) == (None, "Stelle 9 gibt es auf der Seite nicht")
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
                        "antwort": "Der 911 kostet ab 128.700 Euro."}
    assert gesehen == [{"art": "lies", "adresse": "https://porsche.com/911", "stellen": True}]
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
    plan += [{"art": "klicke", "stelle": 77}] + [{"art": "blaettere"}] * 10                                  # erfundene Stelle, dann endlos blättern
    gesehen, nummer = chrome(chef, [START])
    try:
        ergebnis = await schritte.erledige(chef, "Was kostet der 911?")
    finally:
        leitung.melde_ab(chef["id"], nummer)
    assert ergebnis["stand"] == "gelesen" and not ergebnis["steht_auf_der_seite"] and "nicht gefunden" in ergebnis["antwort"]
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
    monkeypatch.setattr(schritte, "grenze_erreicht", lambda firma, art: True)
    _, nummer = chrome(chef, [START])
    try:
        with pytest.raises(schritte.GrenzeErreicht):
            await schritte.erledige(chef, "x")
    finally:
        leitung.melde_ab(chef["id"], nummer)
