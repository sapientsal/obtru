from server.anbieter import tuer as anbieter
from server.meetings import probe
from server.meetings.sortieren import Ergebnis, Punkt


def test_probefaelle_sind_vollstaendig():
    faelle = probe.faelle()
    assert len(faelle) >= 8 and sum(bool(f.get("nichts")) for f in faelle) >= 3
    for fall in faelle:
        assert fall["name"] and fall["art"] in ("nacherzaehlt", "vor_ort") and all(":" in zeile for zeile in fall["zeilen"])
        assert fall.get("nichts") or fall["erwartet"]
        assert all(e.get("fuer") in (None, *probe.PERSONEN) for e in fall.get("erwartet", []))


def test_daten_trennen_sprecher_und_text():
    daten = probe.daten({"art": "vor_ort", "zeilen": ["Jonas Weber: Passt. Um 10:30 Uhr?"]})
    assert daten["mitschrift"] == [{"wer": "Jonas Weber", "text": "Passt. Um 10:30 Uhr?"}]
    assert daten["besitzer"] == "Salem" and len(daten["personen"]) == 2


def test_beurteilung():
    tim = Punkt(art="aufgabe", text="Preisliste schicken", fuer="person-tim", faellig_am="2026-11-27")
    fremd = Punkt(art="aufgabe", text="Auswertung schicken", fuer_name="Frau Petersen")
    selbst = Punkt(art="zusage", text="Wegen des Vertrags melden")
    assert probe.passt({"art": "aufgabe", "soll": ["preisliste"], "fuer": "tim", "faellig": "2026-11-27"}, tim)
    assert not probe.passt({"fuer": "jonas"}, tim) and not probe.passt({"faellig": "2026-11-28"}, tim)
    assert not probe.passt({"art": "zusage"}, tim) and not probe.passt({"soll": ["Bank"]}, tim)
    assert probe.passt({"name": "petersen"}, fremd) and not probe.passt({"name": "petersen"}, tim)
    assert probe.passt({"selbst": True}, selbst) and not probe.passt({"selbst": True}, tim) and not probe.passt({"selbst": True}, fremd)
    assert probe.passt({"offen": True}, selbst) and not probe.passt({"offen": True}, fremd)
    leer, voll = Ergebnis(titel="x", punkte=[]), Ergebnis(titel="x", punkte=[tim, fremd])
    assert probe.beurteile({"nichts": True}, leer) == (True, "nichts") and probe.beurteile({"nichts": True}, voll)[0] is False
    fall = {"erwartet": [{"soll": ["Preisliste"]}, {"name": "Petersen"}], "hoechstens": 2}
    assert probe.beurteile(fall, voll)[0] is True and probe.beurteile({**fall, "hoechstens": 1}, voll)[0] is False
    assert probe.beurteile(fall, Ergebnis(titel="x", punkte=[tim]))[0] is False
    assert "person-tim, 2026-11-27" in probe.beurteile(fall, voll)[1]


async def test_alle_faelle_werden_geprueft_und_fehler_gezaehlt(monkeypatch):
    async def arbeite(auftrag, daten, form):
        if "Ostsee" in str(daten["mitschrift"]):
            raise anbieter.AnbieterFehler("Arbeitskopf: nicht erreichbar")
        return Ergebnis(titel="", punkte=[]), {}

    monkeypatch.setattr(anbieter, "arbeite", arbeite)
    ergebnis = await probe.pruefe_alle()
    assert ergebnis["anzahl"] == len(probe.faelle())
    assert ergebnis["bestanden"] == sum(bool(f.get("nichts")) for f in probe.faelle()) - 1
