from server.anbieter import tuer as anbieter
from server.gedaechtnis import probe
from server.gedaechtnis.arten import gueltig
from server.gedaechtnis.lernen import Aenderung, Ergebnis


def test_probefaelle_sind_vollstaendig():
    faelle = probe.faelle()
    assert len(faelle) >= 10
    assert sum(bool(f.get("nichts")) for f in faelle) >= 4          # auch das Nicht-Merken wird geprüft
    for fall in faelle:
        assert fall["name"] and fall["mensch"]
        assert fall.get("nichts") or fall.get("aktion") in ("bestaetigen", "beenden", "loeschen") or \
            (fall["soll"] and fall["bereich"] in ("ich", "firma"))


def test_daten_enthalten_gespraech_und_bisheriges():
    daten = probe.daten({"mensch": ["Hallo"], "obtru": ["Hi"], "bisher": ["Du schreibst per Du."]})
    assert daten["gespraech"] == [{"wer": "Mensch", "text": "Hallo"}, {"wer": "Obtru", "text": "Hi"}]
    assert daten["bisheriges_gedaechtnis"][0]["text"] == "Du schreibst per Du."
    assert all(gueltig("ich", art) for art in daten["arten"]["ich"])


def neu(bereich, text, aktion="neu"):
    return Ergebnis(aenderungen=[Aenderung(aktion=aktion, bereich=bereich, art="stil", text=text, id="alt-0")])


def test_beurteilung():
    leer = Ergebnis(aenderungen=[])
    assert probe.beurteile({"nichts": True}, leer) == (True, "nichts")
    assert probe.beurteile({"nichts": True}, neu("ich", "x"))[0] is False
    fall = {"soll": ["du"], "bereich": "ich"}
    assert probe.beurteile(fall, neu("ich", "Du schreibst per Du."))[0] is True
    assert probe.beurteile(fall, neu("firma", "Du schreibst per Du."))[0] is False      # falscher Bereich
    assert probe.beurteile(fall, leer)[0] is False
    aendert = {"soll": ["Sie"], "bereich": "ich", "aendert": True}
    assert probe.beurteile(aendert, neu("ich", "Du schreibst per Sie.", "aendern"))[0] is True
    assert probe.beurteile(aendert, neu("ich", "Du schreibst per Sie."))[0] is False     # neu statt geändert


async def test_alle_faelle_werden_geprueft_und_fehler_gezaehlt(monkeypatch):
    async def arbeite(auftrag, daten, form):
        if "kalt" in daten["gespraech"][0]["text"]:
            raise anbieter.AnbieterFehler("Arbeitskopf: nicht erreichbar")
        return Ergebnis(aenderungen=[]), {}

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    ergebnis = await probe.pruefe_alle()
    assert ergebnis["anzahl"] == len(probe.faelle())
    kalt = next(f for f in ergebnis["faelle"] if f["name"] == "Stimmung wird nicht gemerkt")
    assert kalt["bestanden"] is False and "nicht erreichbar" in kalt["ergebnis"]
    assert ergebnis["bestanden"] == sum(bool(f.get("nichts") or f.get("oder_nichts")) for f in probe.faelle()) - 1


def test_beurteilung_von_bestaetigen_beenden_loeschen():
    fall = {"aktion": "beenden"}
    assert probe.beurteile(fall, neu("ich", "", "beenden"))[0] is True
    assert probe.beurteile(fall, neu("ich", "", "loeschen"))[0] is False
    zwei = Ergebnis(aenderungen=[*neu("ich", "", "beenden").aenderungen, *neu("ich", "Neu.").aenderungen])
    assert probe.beurteile(fall, zwei)[0] is False                                      # nicht zusätzlich neu anlegen
    assert probe.beurteile({"aktion": "bestaetigen", "oder_nichts": True}, Ergebnis(aenderungen=[]))[0] is True
    assert probe.daten({"mensch": ["x"], "bisher": ["Alt."], "bisher_art": "vorhaben"})["bisheriges_gedaechtnis"][0]["art"] == "vorhaben"


def test_art_wird_geprueft_wenn_der_fall_sie_vorgibt():
    idee = Ergebnis(aenderungen=[Aenderung(aktion="neu", bereich="ich", art="ideen", text="Du überlegst einen Stromtarif.")])
    assert probe.beurteile({"soll": ["Stromtarif"], "bereich": "ich", "art": "ideen"}, idee)[0] is True
    assert probe.beurteile({"soll": ["Stromtarif"], "bereich": "ich", "art": "vorhaben"}, idee)[0] is False
