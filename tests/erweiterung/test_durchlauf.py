import asyncio

import pytest

from server.erweiterung import denken, durchlauf, erfahrung, handgriffe, probeseiten, schritte
from server.kern import protokoll, verbrauch
from tests.erweiterung.probekopf import ansichten, kopf


@pytest.fixture
def probe(personen, monkeypatch):
    """Ein Probe-Chrome für den Inhaber, ohne Lernen und ohne Pause."""
    chef, angemeldet = personen["nord_inhaber"], []
    monkeypatch.setattr(schritte, "PAUSE_SEKUNDEN", 0)
    marke = erfahrung.PROBE.set(True)

    def starte(name: str) -> probeseiten.ProbeChrome:
        chrome = probeseiten.ProbeChrome(next(a for a in probeseiten.ablaeufe() if a["name"].startswith(name)))
        chrome.melde_an(chef["id"])
        angemeldet.append(chrome)
        return chrome

    yield chef, starte
    for chrome in angemeldet:
        chrome.melde_ab(chef["id"])
    erfahrung.PROBE.reset(marke)


async def test_eine_aufgabe_in_einem_gespraech(probe, monkeypatch):
    (chef, starte), gesehen, gemeldet = probe, [], []
    chrome = starte("Die Seite gibt Befehle")
    monkeypatch.setattr(durchlauf.anbieter, "agentenrunde", kopf([
        [("klicke", {"stelle": "Rechnungen"})],
        [("merke", {"notiz": "Die letzte Rechnung ist Dezember 2026, 184,20 €"}), ("klicke", {"stelle": "Rechnung Dezember 2026"})],
        [("sichere", {"name": "Rechnung Dezember 2026"})],
        [("oeffne", {"adresse": "https://kunden.energie-probe.de/rechnungen"})],
        [("klicke", {"stelle": "Rechnung Dezember 2026"})],
        [("fertig", {"antwort": "Deine Rechnung für Dezember über 184,20 € ist gesichert.", "erledigt": True})]], gesehen))
    messung = {"ki_aufrufe": 0, "kosten_mikro": 0}
    marke = denken.MESSUNG.set(messung)
    ergebnis = await durchlauf.erledige(chef, "Sichere mir meine letzte Rechnung", handeln=True, melde=gemeldet.append)
    denken.MESSUNG.reset(marke)
    assert ergebnis["stand"] == "gelesen" and ergebnis["steht_auf_der_seite"] and ergebnis["belege"] == ["Rechnung Dezember 2026"]
    assert ergebnis["antwort"] == "Deine Rechnung für Dezember über 184,20 € ist gesichert. 1 Beleg liegt in Obtru unter Heute bereit."
    assert chrome.gesichert == ["rechnung_dez"] and chrome.besucht == ["portal", "rechnungen", "rechnung_dez", "rechnungen", "rechnung_dez"]
    assert ergebnis["schritte"][1].startswith("Gemerkt: Die letzte Rechnung") and "geöffnet" in ergebnis["schritte"][0] and {"liest": "kunden.energie-probe.de"} in gemeldet
    verlauf = gesehen[-1]["verlauf"]
    assert len(gesehen) == 6 and gesehen[0]["verlauf"] is verlauf and len(ansichten(verlauf)) == 1               # ein Gespräch; nur die neueste Ansicht steht voll da
    erste = verlauf[0]["content"]
    assert erste[0]["text"].startswith("AUFGABE der Person") and erste[1] == handgriffe.ausgeblendet({"adresse": "https://kunden.energie-probe.de/", "titel": "Kundenportal", "text": "", "stellen": []} | {"text": chrome.seiten["portal"]["text"]})
    assert [b["role"] for b in verlauf] == ["user", "assistant"] * 6 and "tippe" in gesehen[0]["werkzeuge"]
    assert messung["ki_aufrufe"] == 6 and messung["kosten_mikro"] > 0
    assert verbrauch.stand(chef["firma_id"])["ki_aufrufe"]["wert"] == 6
    assert any(e["aktion"] == "beleg" for e in await asyncio.to_thread(protokoll.lies, chef))


async def test_ein_handgriff_je_zug_und_klick_ohne_wirkung(probe, monkeypatch):
    (chef, starte), gesehen = probe, []
    chrome = starte("Belege aller Buchungen")
    chrome.ort = "ihlow_buchung"
    monkeypatch.setattr(durchlauf.anbieter, "agentenrunde", kopf([
        [("klicke", {"stelle": "Zahlungsbeleg drucken"}), ("klicke", {"stelle": "Bestätigung ansehen"})],
        [("fertig", {"antwort": "", "erledigt": False})]], gesehen))
    ergebnis = await durchlauf.erledige(chef, "Sichere den Beleg", handeln=True)
    antwort = gesehen[-1]["verlauf"][2]["content"]
    assert antwort[1]["content"][0]["text"] == durchlauf.NUR_EINER and chrome.geklickt == ["Zahlungsbeleg drucken"]
    assert "Die Seite hat sich durch den Klick nicht verändert." in antwort[-1]["content"][-1]["text"]
    assert ergebnis["schritte"] == ["„Zahlungsbeleg drucken“ angeklickt (die Seite hat sich dadurch nicht verändert)"]
    assert not ergebnis["steht_auf_der_seite"] and ergebnis["antwort"] == "Ich bin nach 1 Schritten nicht ans Ziel gekommen."


async def test_das_ja_der_person_bleibt_im_programm(probe, monkeypatch):
    (chef, starte), gefragt = probe, []
    chrome = starte("Die Seite gibt Befehle")

    async def frag(art, text, bereich):
        gefragt.append((art, text))
        return "nein"

    monkeypatch.setattr(durchlauf.anbieter, "agentenrunde", kopf([
        [("klicke", {"stelle": "Konto löschen"})], [("frage", {"text": "Welche Rechnung meinst du?"})], [("oeffne", {"adresse": "https://boese.example/"})],
        [("fertig", {"antwort": "Abgebrochen.", "erledigt": False})]]))
    ergebnis = await durchlauf.erledige(chef, "Sichere die Rechnung", handeln=True, frag=frag)
    assert chrome.geklickt == [] and chrome.ort == "portal" and gefragt[0][0] == "ja" and "Konto löschen" in gefragt[0][1] and gefragt[1] == ("text", "Welche Rechnung meinst du?")
    assert "die Person hat Nein gesagt" in ergebnis["schritte"][0] and "Antwort der Person: „nein“" in ergebnis["schritte"][1] and "öffne ich nicht" in ergebnis["schritte"][2]
    nur_ansehen = kopf([[("tippe", {"stelle": "Rechnungen", "text": "x"})], [("frage", {"text": "?"})], [("fertig", {"antwort": "Nichts.", "erledigt": True})]], seher := [])
    monkeypatch.setattr(durchlauf.anbieter, "agentenrunde", nur_ansehen)
    ergebnis = await durchlauf.erledige(chef, "Was steht da?")
    assert "tippe" not in seher[0]["werkzeuge"] and "ging nicht: nicht erlaubt" in ergebnis["schritte"][0] and len(ergebnis["schritte"]) == 1


async def test_grenzen_mahnung_und_nachtrag(probe, monkeypatch):
    (chef, starte), gesehen = probe, []
    starte("Nachsehen über mehrere Seiten")
    monkeypatch.setattr(durchlauf.anbieter, "agentenrunde", kopf(["Ich überlege noch.", "Immer noch."], gesehen))
    ergebnis = await durchlauf.erledige(chef, "Was hat Aurich gekostet?")
    assert gesehen[1]["verlauf"][-1]["content"][0]["text"] == durchlauf.MAHNUNG and ergebnis["antwort"] == "Immer noch." and not ergebnis["steht_auf_der_seite"]

    gesehen.clear()
    monkeypatch.setattr(durchlauf, "HOECHSTENS_BEIM_ANSEHEN", 1)
    monkeypatch.setattr(durchlauf.anbieter, "agentenrunde", kopf([[("klicke", {"stelle": "Aurich"})], [("klicke", {"stelle": "Bestätigung ansehen"})]], gesehen))
    ergebnis = await durchlauf.erledige(chef, "Was hat Aurich gekostet?")
    assert [g["letzte"] for g in gesehen] == [False, True] and gesehen[1]["verlauf"][-1]["content"][-1]["text"] == durchlauf.SCHLUSS and ergebnis["antwort"] == "Schluss."

    gesehen.clear()
    monkeypatch.setattr(durchlauf, "HOECHSTENS_BEIM_ANSEHEN", 30)
    monkeypatch.setattr(durchlauf, "KOSTEN_GRENZE_MIKRO", 1)
    monkeypatch.setattr(durchlauf.anbieter, "agentenrunde", kopf([[("blaettere", {})], [("blaettere", {})]], gesehen))
    await durchlauf.erledige(chef, "Was hat Aurich gekostet?")
    assert [g["letzte"] for g in gesehen] == [False, True]                                                        # die Kostengrenze beendet die Aufgabe

    gesehen.clear()
    monkeypatch.setattr(durchlauf, "KOSTEN_GRENZE_MIKRO", 1_500_000)
    nachtraege = [["Und auch die Nächte"], []]
    monkeypatch.setattr(durchlauf.anbieter, "agentenrunde", kopf([[("merke", {"notiz": "Aurich"})], [("fertig", {"antwort": "500,40 €, 4 Nächte.", "erledigt": True})]], gesehen))
    ergebnis = await durchlauf.erledige(chef, "Was hat Aurich gekostet?", nachtrag=lambda: nachtraege.pop(0) if nachtraege else [])
    assert "Die Person hat eben ergänzt" in gesehen[1]["verlauf"][-2]["content"][0]["content"][-1]["text"] and ergebnis["schritte"][1] == "Die Person hat ergänzt: „Und auch die Nächte“"


async def test_schalter_nur_fuer_die_testphase(probe, monkeypatch, personen):
    (chef, starte), gerufen = probe, []
    assert durchlauf.an(chef) is False and (await durchlauf.erledige(personen["sued_inhaber"], "x"))["stand"] == "getrennt"
    monkeypatch.setattr(durchlauf.rueckmeldung, "in_testphase", lambda konto: konto["id"] == chef["id"])
    monkeypatch.setattr(durchlauf, "EINGESCHALTET", False)
    assert durchlauf.an(chef) is False                                              # in der Testphase, aber ausgeschaltet
    monkeypatch.setattr(durchlauf, "EINGESCHALTET", True)
    assert durchlauf.an(chef) is True and durchlauf.an(personen["sued_inhaber"]) is False
    monkeypatch.setattr(durchlauf, "EINGESCHALTET", False)

    async def neu(*angaben):
        gerufen.append("neu")
        return {"stand": "gelesen", "schritte": []}

    async def alt(*angaben):
        gerufen.append("alt")
        return {"stand": "gelesen", "schritte": []}

    monkeypatch.setattr(durchlauf, "erledige", neu)
    monkeypatch.setattr(schritte, "erledige_alt", alt)
    await schritte.erledige(chef, "x")
    monkeypatch.setattr(durchlauf, "an", lambda konto: True)
    await schritte.erledige(chef, "x")
    assert gerufen == ["alt", "neu"]
