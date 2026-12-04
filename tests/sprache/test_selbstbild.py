from server.sprache import selbstbild
from tests.post.hilfe import verbinde


def test_selbstbild_sagt_was_wirklich_verbunden_ist(personen, monkeypatch):
    chef = personen["nord_inhaber"]
    ohne = selbstbild.fuer(chef)
    assert ohne.startswith("Was du gerade kannst") and "kein Postfach verbunden" in ohne and "Sag nie „keine neuen Mails“" in ohne
    assert "gerade nicht verbunden" in ohne and "Über Code, Programmierung" in ohne and "Seiten oder Fenster schließen" in ohne
    verbinde(monkeypatch, chef, bezeichnung="Geschäftlich")
    verbinde(monkeypatch, chef, email="salem@privat.test", fach="zwei", bezeichnung="Privat")
    from server.anbindungen import verbindung
    verbindung.melde(chef, "outlook", "Anmeldung gilt nicht mehr", fach="zwei")
    monkeypatch.setattr(selbstbild.erweiterung, "verbunden", lambda konto: True)
    mit = selbstbild.fuer(chef)
    assert "2 Postfächer verbunden (Geschäftlich, Privat)" in mit and "Gestört und zurzeit nicht lesbar: Privat" in mit
    assert "Seiten öffnen, lesen und dort Aufgaben erledigen" in mit and "kein Postfach verbunden" not in mit
    assert "kein Postfach verbunden" in selbstbild.fuer(personen["nord_mitarbeiter"])


def test_verbunden_aber_lesen_aus_ist_nicht_kein_postfach():
    """Aus dem Gespräch vom 03.12.2026: In den Anbindungen stand „verbunden“, Obtru sagte „kein Postfach verbunden“."""
    bild = selbstbild.text([], False, ["omar@firma.test"])
    assert "omar@firma.test ist verbunden, aber das Lesen ist ausgeschaltet" in bild and "Obtru darf mein Gmail-Postfach lesen" in bild
    assert "Es ist kein Postfach verbunden" not in bild
    assert "Lesen ist ausgeschaltet: Zweit" in selbstbild.text([{"name": "Haupt", "gestoert": False}], False, ["Zweit"])
