import asyncio

import pytest

from server.anbieter import tuer as anbieter
from server.anbieter.tuer import ENDE
from server.sprache import testlauf, testsaetze
from tests.sprache.hilfe import FalscherDenker, FalscherSprecher, FalscherZuhoerer

TON = bytes([0, 40]) * 3200    # 0,2 Sekunden, laut genug für die Sprechuhr


class Zuhoerer(FalscherZuhoerer):
    """Meldet das Satzende, sobald die Aufnahme durch ist und Stille kommt."""

    def __init__(self, text):
        super().__init__()
        self.text, self.gemeldet = text, False

    async def sende(self, ton):
        await super().sende(ton)
        if not self.gemeldet and not any(ton):
            self.gemeldet = True
            self.sag(ENDE, self.text)


@pytest.fixture
def anbieter_nachgebaut(monkeypatch):
    gebaut = {"zuhoerer": [], "wahl": None}

    def baue_zuhoerer(voreilig, ende, frueh, schluesselwoerter=None):
        gebaut["schwellen"] = (voreilig, ende, frueh)
        gebaut["zuhoerer"].append(Zuhoerer("Guten Morgen was ist heute wichtig"))
        return gebaut["zuhoerer"][-1]

    async def baue_sprecher(stimme, modell, laufend):
        gebaut["wahl"] = (stimme, modell, laufend)
        return FalscherSprecher()

    async def bewerte(faelle):
        return {}, {"modell": "claude-opus-5-5", "eingabe": 1, "ausgabe": 1}

    monkeypatch.setattr(anbieter, "bewerte_antworten", bewerte)
    monkeypatch.setattr(anbieter, "baue_zuhoerer", baue_zuhoerer)
    monkeypatch.setattr(anbieter, "baue_denker", lambda name: FalscherDenker())
    monkeypatch.setattr(anbieter, "baue_sprecher", baue_sprecher)
    return gebaut


async def schnell(_sekunden):
    await asyncio.sleep(0)


def test_verstanden_vergleicht_ohne_satzzeichen_und_grossschreibung():
    assert testlauf.verstanden("Guten Morgen, was ist heute wichtig?", "guten morgen was ist heute wichtig") == 1.0
    assert testlauf.verstanden("Worauf warte ich?", "Vorauf warte ich") > 0.8
    assert testlauf.verstanden("Ja.", "") == 0.0


async def test_aufnahme_wird_vorgespielt_und_beantwortet(anbieter_nachgebaut):
    einstellungen = {"stimme": "s1", "laufend": False, "voreilig": False, "schwelleEnde": 0.6}
    bericht = await testlauf.spiele_satz(TON, einstellungen, "Anweisung", schlafe=schnell)
    assert bericht["frage"] == "Guten Morgen was ist heute wichtig"
    assert bericht["antwort"] == "Guten Morgen. Heute ist viel los."
    assert bericht["schritte"]["antwortzeit"] is not None
    assert anbieter_nachgebaut["wahl"] == ("s1", None, False)
    assert anbieter_nachgebaut["schwellen"] == (False, 0.6, None)
    zuhoerer = anbieter_nachgebaut["zuhoerer"][0]
    assert b"".join(zuhoerer.ton[:3]) == TON[:7680] and zuhoerer.geschlossen


async def test_ohne_antwort_gibt_es_einen_fehler_statt_ewig_zu_warten(anbieter_nachgebaut, monkeypatch):
    monkeypatch.setattr(testlauf, "MAX_WARTEN_SEKUNDEN", 0.05)
    monkeypatch.setattr(anbieter, "baue_zuhoerer", lambda *_: FalscherZuhoerer())
    bericht = await testlauf.spiele_satz(TON, {}, "Anweisung", schlafe=schnell)
    assert "Keine Antwort" in bericht["fehler"]


async def test_ganzer_lauf_wird_gespeichert_und_zusammengefasst(personen, anbieter_nachgebaut, monkeypatch):
    monkeypatch.setattr(testlauf, "STUECK_SEKUNDEN", 0)
    wer = personen["nord_inhaber"]
    with pytest.raises(ValueError, match="noch kein Satz"):
        testlauf.starte(wer, {})
    await asyncio.to_thread(testsaetze.speichere_aufnahme, wer, 1, TON)
    await asyncio.to_thread(testsaetze.speichere_aufnahme, wer, 3, TON)
    lauf_id = testlauf.starte(wer, {"voreilig": False})
    with pytest.raises(ValueError, match="läuft schon"):
        testlauf.starte(wer, {})
    await asyncio.gather(*testlauf._laufend)
    lauf = (await asyncio.to_thread(testlauf.liste, wer))[0]
    assert lauf["id"] == lauf_id and lauf["status"] == "fertig" and lauf["geplant"] == 2
    assert [e["nr"] for e in lauf["ergebnisse"]] == [1, 3]
    assert lauf["ergebnisse"][0]["verstanden"] == 1.0 and lauf["ergebnisse"][0]["erwartet"] == "beantworten"
    assert lauf["zusammenfassung"]["anzahl"] == 2 and lauf["zusammenfassung"]["gemessen"] == 2
    assert lauf["zusammenfassung"]["fehler"] == 0
    assert await asyncio.to_thread(testlauf.liste, personen["sued_inhaber"]) == []


def test_zusammenfassung_zaehlt_schnelle_antworten_und_fehler():
    ergebnisse = [
        {"schritte": {"antwortzeit": 0.8}, "verstanden": 1.0, "fehler": ""},
        {"schritte": {"antwortzeit": 1.4}, "verstanden": 0.5, "fehler": ""},
        {"schritte": {}, "verstanden": 0.0, "fehler": "Keine Antwort"},
    ]
    werte = testlauf.zusammenfassung(ergebnisse)
    assert (werte["anzahl"], werte["gemessen"], werte["im_ziel"], werte["fehler"]) == (3, 2, 1, 1)
    assert werte["verstanden"] == 0.5 and werte["mitte"] == 1.1
    assert testlauf.zusammenfassung([])["verstanden"] is None


def test_varianten_decken_scharf_bis_vorsichtig_ab_und_behalten_die_stimme():
    liste = testlauf.varianten({"stimme": "s1", "kopf": "claude"})
    assert len(liste) == 6
    assert {(v["schwelleEnde"], v["schwelleFrueh"]) for v in liste} == {
        (0.5, 0.3), (0.5, 0.4), (0.6, 0.3), (0.6, 0.4), (0.7, 0.3), (0.7, 0.4)}
    assert all(v["stimme"] == "s1" and v["voreilig"] for v in liste)


def lauf(name, mitte, abgeschnitten, fehler=0, status="fertig"):
    return {"id": name, "status": status, "einstellungen": {"name": name}, "zusammenfassung": {
        "mitte": mitte, "im_ziel": 1, "anzahl": 30, "abgeschnitten": abgeschnitten, "fehler": fehler,
        "passt": 28, "beurteilt": 30}}


def test_rangliste_bevorzugt_brauchbar_vor_schnell():
    liste = testlauf.rangliste([
        lauf("vorsichtig", 1.2, 1), lauf("scharf", 0.7, 6), lauf("mittel", 0.9, 1),
        lauf("ausfall", 0.6, 1, fehler=2), lauf("unfertig", None, 0, status="laeuft"),
    ])
    assert [eintrag["id"] for eintrag in liste] == ["mittel", "vorsichtig", "ausfall", "scharf"]
    assert [eintrag["brauchbar"] for eintrag in liste] == [True, True, False, False]
    assert testlauf.rangliste([]) == []


def test_zusammenfassung_zaehlt_urteile_und_abgeschnittene_saetze():
    ergebnisse = [
        {"schritte": {"antwortzeit": 0.8}, "verstanden": 1.0, "fehler": "", "urteil": {"passt": True, "knapp": True}},
        {"schritte": {"antwortzeit": 0.9}, "verstanden": 0.4, "fehler": "", "urteil": {"passt": False, "knapp": True}},
        {"schritte": {"antwortzeit": 1.2}, "verstanden": 1.0, "fehler": ""},
    ]
    werte = testlauf.zusammenfassung(ergebnisse)
    assert (werte["abgeschnitten"], werte["beurteilt"], werte["passt"], werte["knapp"]) == (1, 2, 1, 2)


async def test_lauf_wird_beurteilt_und_gebucht(personen, anbieter_nachgebaut, monkeypatch):
    from server.kern import protokoll

    async def bewerte(faelle):
        return {f["nr"]: {"nr": f["nr"], "reaktion": "beantworten", "passt": True, "knapp": False, "grund": "zu lang"}
                for f in faelle}, {"modell": "claude-opus-5-5", "eingabe": 500, "ausgabe": 50}

    monkeypatch.setattr(anbieter, "bewerte_antworten", bewerte)
    monkeypatch.setattr(testlauf, "STUECK_SEKUNDEN", 0)
    wer = personen["nord_inhaber"]
    await asyncio.to_thread(testsaetze.speichere_aufnahme, wer, 1, TON)
    lauf_id = testlauf.starte(wer, {"voreilig": False})
    await asyncio.gather(*testlauf._laufend)
    fertig = (await asyncio.to_thread(testlauf.liste, wer))[0]
    assert fertig["ergebnisse"][0]["urteil"]["grund"] == "zu lang"
    assert (fertig["zusammenfassung"]["passt"], fertig["zusammenfassung"]["knapp"]) == (1, 0)
    aktionen = {e["aktion"]: e for e in await asyncio.to_thread(protokoll.lies, wer)}
    assert aktionen["antwort"]["einzelheiten"]["testlauf"] == str(lauf_id)
    assert aktionen["antwort"]["kosten_mikro"] > 0
    assert aktionen["schiedsrichter"]["kosten_mikro"] == 3000
    assert "minuten" in aktionen["gespraech"]["einzelheiten"]      # auch das Zuhören im Test wird gebucht


async def test_schiedsrichter_faellt_aus_der_lauf_bleibt(personen, anbieter_nachgebaut, monkeypatch):
    async def kaputt(faelle):
        raise anbieter.AnbieterFehler("Schiedsrichter: nicht erreichbar")

    monkeypatch.setattr(anbieter, "bewerte_antworten", kaputt)
    monkeypatch.setattr(testlauf, "STUECK_SEKUNDEN", 0)
    wer = personen["nord_inhaber"]
    await asyncio.to_thread(testsaetze.speichere_aufnahme, wer, 1, TON)
    testlauf.starte(wer, {})
    await asyncio.gather(*testlauf._laufend)
    fertig = (await asyncio.to_thread(testlauf.liste, wer))[0]
    assert fertig["status"] == "fertig" and "nicht erreichbar" in fertig["ergebnisse"][0]["urteil_fehler"]


async def test_reihe_laeuft_alle_stellungen_nacheinander(personen, anbieter_nachgebaut, monkeypatch):
    async def bewerte(faelle):
        return {}, {"modell": "claude-opus-5-5", "eingabe": 1, "ausgabe": 1}

    monkeypatch.setattr(anbieter, "bewerte_antworten", bewerte)
    monkeypatch.setattr(testlauf, "STUECK_SEKUNDEN", 0)
    wer = personen["nord_inhaber"]
    await asyncio.to_thread(testsaetze.speichere_aufnahme, wer, 1, TON)
    reihe = testlauf.starte_reihe(wer, {"stimme": "s1"})
    wartend = await asyncio.to_thread(testlauf.liste, wer)
    assert sorted(lauf["status"] for lauf in wartend) == ["laeuft"] + ["wartet"] * 5
    await asyncio.gather(*testlauf._laufend)
    laeufe = await asyncio.to_thread(testlauf.liste, wer)
    assert len(laeufe) == 6 and all(lauf["status"] == "fertig" and lauf["reihe"] == reihe for lauf in laeufe)
    uebersicht = testlauf.reihen(laeufe)[0]
    assert (uebersicht["laeufe"], uebersicht["fertig"], uebersicht["laeuft"]) == (6, 6, False)
    assert len(uebersicht["rangliste"]) == 6 and uebersicht["rangliste"][0]["brauchbar"]
