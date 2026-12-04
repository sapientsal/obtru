from server.anrufe import auswerten, probe
from tests.anrufe.beispiel import MITSCHRIFT, URTEIL


def test_faelle_sind_vollstaendig():
    faelle = probe.faelle()
    assert len(faelle) >= 4 and any(f.get("leer") for f in faelle)
    for fall in faelle:
        zeilen = probe.mitschrift(fall)
        assert fall["name"] and {z["wer"] for z in zeilen} == {"Stimme 1", "Stimme 2"} and fall["verkaeufer"] in ("Stimme 1", "Stimme 2")
        assert set(fall["ergebnis"]) <= set(auswerten.Auswertung.model_fields["ergebnis"].annotation.__args__) and len(fall["gesamt"]) == 2
        assert set(fall.get("phasen", {})) <= set(auswerten.PHASEN) and sum(len(z["text"].split()) for z in zeilen) >= auswerten.MINDESTENS_WOERTER


def test_beurteilen_nach_festen_erwartungen():
    sauber = auswerten.bereinige(URTEIL, MITSCHRIFT)
    fall = {"verkaeufer": "Stimme 1", "ergebnis": ["angebot"], "typ": ["preisfokus"], "gesamt": [8, 10], "phasen": {"abschluss": [4, 5]}, "einwaende": ["Preis|teuer"],
            "soll": ["Rechnung|rechnet"]}
    assert probe.beurteile(fall, sauber) == []
    schlecht = {**fall, "verkaeufer": "Stimme 2", "ergebnis": ["termin"], "typ": ["macher"], "gesamt": [1, 4], "phasen": {"abschluss": [1, 2]}, "einwaende": ["Datenschutz"],
                "soll": ["Donnerstag"], "hoechstens_einwaende": 0}
    assert probe.beurteile(schlecht, sauber) == [
        "hält „Stimme 1“ für den Verkäufer", "Ergebnis angebot statt termin", "Kundenart typ: preisfokus statt macher", "Gesamtnote 10, erwartet 1 bis 4",
        "Phase abschluss: Note 5, erwartet 1 bis 2", "Einwand „Datenschutz“ nicht erkannt", "1 Einwände, das sind zu viele", "„Donnerstag“ kommt nirgends vor"]
    assert probe.beurteile({**fall, "folgen": ["termin 2026-12-07T15:00", "mail"]}, {**sauber, "folgeschritte": [{"art": "termin", "wann": "2026-12-07T15:00"}]}) == [
        "Folgeschritt „mail“ fehlt (gefunden: termin 2026-12-07T15:00)"]
    assert probe.beurteile({**fall, "leer": True}, sauber) == ["wertet ein Gespräch aus, das kein Kundengespräch ist"]
    assert "Verbesserung ohne konkreten besseren Weg" in probe.beurteile(fall, {**sauber, "verbesserungen": []})


async def test_probe_laeuft_ohne_datenbank(monkeypatch):
    async def arbeite(auftrag, daten, form, beilagen=None, muehe="medium"):
        return URTEIL.model_copy(update={"verkaeufer": "Stimme 1"}), {}

    monkeypatch.setattr(auswerten.anbieter, "arbeite", arbeite)
    ergebnis = await probe.pruefe_alle()
    assert ergebnis["anzahl"] == len(probe.faelle()) and all("maengel" in f and "kennzahlen" in f for f in ergebnis["faelle"]) and ergebnis["bestanden"] < ergebnis["anzahl"]
