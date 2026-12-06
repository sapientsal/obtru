from server.anbieter import tuer as anbieter
from server.aufgaben import probe
from server.aufgaben.erkennen import Ergebnis, Fund


def test_probefaelle_sind_vollstaendig():
    faelle = probe.faelle()
    assert len(faelle) >= 12
    assert sum(bool(f.get("nichts")) for f in faelle) >= 5          # auch das Nicht-Anlegen wird geprüft
    for fall in faelle:
        assert fall["name"] and fall["mensch"]
        assert fall.get("nichts") or fall.get("erledigt") or fall["soll"]
        assert fall.get("fuer") in (None, *probe.PERSONEN)


def test_daten_enthalten_gespraech_heute_und_offene():
    daten = probe.daten({"mensch": ["Hallo"], "obtru": ["Hi"], "offen": ["Steuerberater anrufen"]})
    assert daten["gespraech"] == [{"wer": "Sprecher", "text": "Hallo"}, {"wer": "Obtru", "text": "Hi"}]
    assert daten["offene_aufgaben"] == [{"id": "offen-0", "titel": "Steuerberater anrufen", "faellig_am": None}]
    assert daten["heute"]["wochentag"] == "Donnerstag" and len(daten["personen"]) == 2


def eine(**werte):
    return Ergebnis(aufgaben=[Fund(aktion="neu", **werte)])


def test_beurteilung():
    leer = Ergebnis(aufgaben=[])
    assert probe.beurteile({"nichts": True}, leer) == (True, "nichts")
    assert probe.beurteile({"nichts": True}, eine(titel="x"))[0] is False
    fall = {"soll": ["steuerberater"], "ausdruecklich": True, "faellig": "2026-11-27"}
    gut = {"titel": "Steuerberater anrufen", "ausdruecklich": True, "faellig_am": "2026-11-27"}
    assert probe.beurteile(fall, eine(**gut))[0] is True
    assert probe.beurteile(fall, eine(**{**gut, "ausdruecklich": False}))[0] is False
    assert probe.beurteile(fall, eine(**{**gut, "faellig_am": "2026-11-28"}))[0] is False
    assert probe.beurteile(fall, eine(**{**gut, "fuer": "person-tim"}))[0] is False       # nicht für andere
    assert probe.beurteile(fall, leer)[0] is False
    assert probe.beurteile(fall, Ergebnis(aufgaben=[Fund(aktion="neu", **gut)] * 2))[0] is False   # eine zu viel
    fuer = {"soll": ["Paten"], "fuer": "jonas"}
    assert probe.beurteile(fuer, eine(titel="Patenmodell", fuer="person-jonas"))[0] is True
    assert probe.beurteile({"soll": ["x"], "art": "zusage"}, eine(titel="x"))[0] is False
    erledigt = Ergebnis(aufgaben=[Fund(aktion="erledigt", id="offen-0")])
    assert probe.beurteile({"erledigt": True}, erledigt)[0] is True
    assert probe.beurteile({"erledigt": True}, eine(titel="Steuerberater"))[0] is False


async def test_alle_faelle_werden_geprueft_und_fehler_gezaehlt(monkeypatch):
    async def arbeite(auftrag, daten, form):
        if "Hamburg" in daten["gespraech"][0]["text"]:
            raise anbieter.AnbieterFehler("Arbeitskopf: nicht erreichbar")
        return Ergebnis(aufgaben=[]), {}

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    ergebnis = await probe.pruefe_alle()
    assert ergebnis["anzahl"] == len(probe.faelle())
    hamburg = next(f for f in ergebnis["faelle"] if f["name"] == "Überlegung ist keine Aufgabe")
    assert hamburg["bestanden"] is False and "nicht erreichbar" in hamburg["ergebnis"]
    assert ergebnis["bestanden"] == sum(bool(f.get("nichts")) for f in probe.faelle()) - 1
