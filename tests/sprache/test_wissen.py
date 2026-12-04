import pytest

from server.gedaechtnis import ablage
from server.gedaechtnis import tuer as gedaechtnis
from server.sprache import aussprache, lage, wissen


@pytest.fixture(autouse=True)
def ohne_aussprache(monkeypatch):
    """Die Begriffe für die Aussprache prüft test_aussprache; hier geht es um den Rest des Wissens."""
    monkeypatch.setattr(aussprache, "als_text", lambda konto: "")
    monkeypatch.setattr(wissen.termine, "als_text", lambda konto: "")       # die Termine prüft tests/termine
    monkeypatch.setattr(wissen.recherche, "als_text", lambda konto: "")     # die Websuche prüft tests/recherche
    monkeypatch.setattr(wissen.erweiterung, "als_text", lambda konto: "")   # das Öffnen von Seiten prüft tests/erweiterung
    monkeypatch.setattr(wissen.leads, "als_text", lambda konto: "")         # die Lead-Recherche prüft tests/leads
    monkeypatch.setattr(wissen.agenten, "als_text", lambda konto: "")       # das Anhalten prüft tests/agenten/test_stopp.py
    monkeypatch.setattr(wissen.selbstbild, "fuer", lambda konto: "")        # das Selbstbild prüft test_selbstbild.py


def test_wissen_ist_gedaechtnis_plus_alter_freitext(personen):
    wer = personen["nord_inhaber"]
    assert wissen.fuer(wer) == ""
    lage.speichere(wer, "Ich warte auf den Vertrag.")
    ablage.lege_an(wer, "ich", "stil", "Du schreibst per Du.", "gesagt")
    text = wissen.fuer(wer)
    assert "- Du schreibst per Du." in text and text.endswith("Ich warte auf den Vertrag.")


def test_offene_aufgaben_gehoeren_zum_wissen(personen):
    from server.aufgaben import ablage as aufgaben

    wer = personen["nord_inhaber"]
    aufgaben.lege_an(wer, "Steuerberater anrufen")
    assert wissen.fuer(wer) == "Offene Aufgaben der Person:\n- Steuerberater anrufen"
    aufgaben.lege_an(wer, "Liste fertig machen", herkunft="nebenbei", vorschlag=True)
    assert wissen.fuer(wer).endswith("Wartet auf ein Ja der Person (zu finden unter „Heute“):\n- Vorschlag für eine Aufgabe: Liste fertig machen")


def test_alter_freitext_wird_einmal_uebernommen_und_dann_entfernt(personen, monkeypatch):
    wer, gelernt = personen["nord_inhaber"], []
    monkeypatch.setattr(gedaechtnis, "starte_lernen", lambda konto, gespraech, herkunft=None: gelernt.append((gespraech, herkunft)))
    assert wissen.uebernimm_lage(wer) is False
    lage.speichere(wer, "Ich bin Geschäftsführer.")
    assert wissen.uebernimm_lage(wer) is True
    assert gelernt == [([{"role": "user", "content": "Ich bin Geschäftsführer."}], "uebernommen")]
    assert lage.lies(wer) == "" and wissen.uebernimm_lage(wer) is False


def test_was_aufgefallen_ist_gehoert_zum_wissen(personen):
    from datetime import date

    from server.hinweise import ablage as hinweise

    wer = personen["nord_inhaber"]
    hinweise.ersetze(wer, date(2026, 11, 26), [{"art": "wartet", "titel": "Zusage wartet", "text": "Du wolltest bei WOBCOM nachfassen."}])
    assert wissen.fuer(wer).endswith("- Zusage wartet: Du wolltest bei WOBCOM nachfassen.") and "aufgefallen" in wissen.fuer(wer)


def test_das_selbstbild_steht_vorn(personen, monkeypatch):
    monkeypatch.setattr(wissen.selbstbild, "fuer", lambda konto: "Was du gerade kannst: SELBSTBILD")
    ablage.lege_an(personen["nord_inhaber"], "ich", "stil", "Du schreibst per Du.", "gesagt")
    text = wissen.fuer(personen["nord_inhaber"])
    assert text.startswith("Was du gerade kannst: SELBSTBILD") and "Du schreibst per Du." in text and "Das Postfach ist verbunden" not in text


def test_festes_wissen_steht_vor_dem_was_sich_aendert(personen, monkeypatch):
    """Analyse vom 03.12.2026: Der Umgang mit den Bereichen bleibt gleich und steht vorn; Gedächtnis und Post ändern sich und stehen hinten."""
    wer = personen["nord_inhaber"]
    monkeypatch.setattr(wissen.erweiterung, "als_text", lambda konto: "Websites öffnen: so geht das.")
    ablage.lege_an(wer, "ich", "stil", "Du schreibst per Du.", "gesagt")
    fest, wechselnd = wissen.fuer(wer).split(wissen.TRENNER)
    assert fest == "Websites öffnen: so geht das." and "- Du schreibst per Du." in wechselnd
    monkeypatch.setattr(wissen.erweiterung, "als_text", lambda konto: "")
    assert wissen.TRENNER not in wissen.fuer(wer)                      # nur ein Teil: kein Trenner
