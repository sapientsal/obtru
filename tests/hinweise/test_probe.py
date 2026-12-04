from server.anbieter import tuer as anbieter
from server.hinweise import probe
from server.hinweise.erkennen import Ergebnis, Hinweis


def test_probefaelle_sind_vollstaendig():
    faelle = probe.faelle()
    assert len(faelle) >= 8 and sum(bool(f.get("nichts")) for f in faelle) >= 3       # auch das Schweigen wird geprüft
    for fall in faelle:
        assert fall["name"] and (fall.get("nichts") or fall["erwartet"])
        probe.daten(fall)                                                              # jede Zeile lässt sich lesen


def test_daten_lesen_gedaechtnis_und_aufgaben():
    daten = probe.daten({"gedaechtnis": ["regel | 2026-11-10 | Angebote über 5.000 Euro | gibt der Chef frei."],
                         "aufgaben": ["zusage | 2026-11-17 | - | Bei WOBCOM nachfassen", "aufgabe | 2026-11-10 | 2026-11-14 | Liste machen"],
                         "weg": ["Alt"]})
    assert daten["gedaechtnis"] == [{"bereich": "firma", "art": "regel", "text": "Angebote über 5.000 Euro | gibt der Chef frei.",
                                     "seit": "2026-11-10", "nur_vorschlag": False}]
    assert [(a["art"], a["faellig_am"]) for a in daten["aufgaben_und_zusagen"]] == [("zusage", None), ("aufgabe", "2026-11-14")]
    assert daten["zuletzt_weggeraeumt"] == ["Alt"] and daten["heute"]["wochentag"] == "Donnerstag"


def test_beurteilung():
    wartet = Hinweis(art="wartet", titel="Zusage wartet seit 9 Tagen", text="Du wolltest bei WOBCOM nachfassen.")
    leer, eins = Ergebnis(hinweise=[]), Ergebnis(hinweise=[wartet])
    assert probe.beurteile({"nichts": True}, leer) == (True, "nichts") and probe.beurteile({"nichts": True}, eins)[0] is False
    fall = {"erwartet": [{"art": "wartet", "soll": ["wobcom"]}], "hoechstens": 1}
    assert probe.beurteile(fall, eins)[0] is True and probe.beurteile(fall, leer)[0] is False
    assert probe.beurteile({"erwartet": [{"art": "fokus", "soll": ["wobcom"]}]}, eins)[0] is False
    assert probe.beurteile({**fall, "hoechstens": 0}, eins)[0] is False
    assert probe.beurteile({**fall, "verboten": ["nachfassen"]}, eins)[0] is False


async def test_alle_faelle_werden_geprueft_und_fehler_gezaehlt(monkeypatch):
    async def arbeite(auftrag, daten, form):
        if daten["zuletzt_weggeraeumt"]:
            raise anbieter.AnbieterFehler("Arbeitskopf: nicht erreichbar")
        return Ergebnis(hinweise=[]), {}

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    ergebnis = await probe.pruefe_alle()
    assert ergebnis["anzahl"] == len(probe.faelle())
    assert ergebnis["bestanden"] == sum(bool(f.get("nichts")) for f in probe.faelle()) - 1
