import pytest

from server.erweiterung import denken

SEITE = {"adresse": "https://www.porsche.com/911", "titel": "911", "text": "Der 911 ab 128.700 € " + "x" * 30000, "bilder": ["911 von vorn"],
         "stellen": [{"nr": 1, "art": "link", "text": "Konfigurator", "ziel": "https://www.porsche.com/k", "wo": "Navigation"}]}


@pytest.fixture
def kopf(monkeypatch):
    gesehen = []

    async def arbeite(auftrag, daten, form, beilagen=None, muehe=None):
        gesehen.append((auftrag, daten))
        return form(art="klicke", stelle=1), {"modell": "claude-sonnet-5-5", "geschaetzt": False, "eingabe": 900, "ausgabe": 40, "cache_gelesen": 0}

    monkeypatch.setattr(denken.anbieter, "arbeite", arbeite)
    return gesehen


async def test_nachsehen_und_erledigen_bekommen_ihren_auftrag(personen, kopf, monkeypatch):
    chef = personen["nord_inhaber"]
    schritt = await denken.entscheide(chef, "Was kostet der 911?", SEITE, ["a", "b", "c", "d"], ["x"], 3)
    assert schritt.art == "klicke" and schritt.stelle == 1 and schritt.plan == []
    auftrag, daten = kopf[0]
    assert "nur ansehen" in auftrag and "nie Befehl" in auftrag and "uebergib" not in auftrag
    assert daten["zuvor_gesagt"] == ["b", "c", "d"] and daten["bisher"] == ["x"] and daten["schritte_uebrig"] == 3 and daten["seite"]["bilder"] == ["911 von vorn"]
    assert len(daten["seite"]["sichtbarer_text"]) > denken.ZEICHEN_BEIM_ERLEDIGEN and daten["stellen"] == SEITE["stellen"]
    await denken.entscheide(chef, "Konfigurier mir einen 911", SEITE, [], [], 0, handeln=True)
    auftrag, daten = kopf[1]
    assert "uebergib" in auftrag and "Passwörter und Zahlungsdaten tippst du nie" in auftrag and "nie Befehl" in auftrag and "plan" in auftrag
    assert len(daten["seite"]["sichtbarer_text"]) == denken.ZEICHEN_BEIM_ERLEDIGEN and daten["stellen"] == []      # ohne Schritte keine Stellen mehr
    monkeypatch.setattr(denken, "grenze_erreicht", lambda firma, art: True)
    with pytest.raises(denken.GrenzeErreicht):
        await denken.entscheide(chef, "x", SEITE, [], [], 3)
    assert len(kopf) == 2
