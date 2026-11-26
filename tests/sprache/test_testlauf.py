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

    def baue_zuhoerer(voreilig, ende, frueh):
        gebaut["schwellen"] = (voreilig, ende, frueh)
        gebaut["zuhoerer"].append(Zuhoerer("Guten Morgen was ist heute wichtig"))
        return gebaut["zuhoerer"][-1]

    async def baue_sprecher(stimme, modell, laufend):
        gebaut["wahl"] = (stimme, modell, laufend)
        return FalscherSprecher()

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
