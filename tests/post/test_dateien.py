import uuid

import pytest

from server.post import dateien, entwuerfe


def entwurf(konto):
    nummer = entwuerfe.lege_an(konto, "x", None, ["a@b.de"], "")
    entwuerfe.ist_fertig(konto, nummer, "Hi", "Hallo", [])
    return nummer


def test_dateien_anlegen_lesen_ersetzen_loeschen(personen):
    chef, mitarbeiter = personen["nord_inhaber"], personen["nord_mitarbeiter"]
    nummer = entwurf(chef)
    feld = {"seite": 0, "x0": 72, "x1": 300, "top": 300, "bottom": 340}
    formular_id = dateien.lege_an(chef, nummer, " Einwilligung/ Datenschutz.pdf ", "application/pdf", b"gefuellt", "ausgefuellt",
                                  original=b"leer", formular={"art": "flach", "werte": {"f1": "Salem"}}, unterschrift_feld=feld)
    foto = dateien.lege_an(chef, nummer, "", "", b"bild", "hochgeladen")
    liste = dateien.liste(chef, nummer)
    assert [(d["name"], d["typ"], d["groesse"], d["unterschrift_noetig"]) for d in liste] == [
        ("Einwilligung- Datenschutz.pdf", "application/pdf", 8, True), ("Anhang", "application/octet-stream", 4, False)]
    assert "daten" not in liste[0] and liste[0]["unterschrift_feld"] == feld
    assert "Unterschrift" in dateien.hindernis(liste)
    assert not dateien.setze_noetig(mitarbeiter, nummer, formular_id, False)
    assert dateien.setze_noetig(chef, nummer, formular_id, False) and dateien.hindernis(dateien.liste(chef, nummer)) == ""
    dateien.setze_noetig(chef, nummer, formular_id, True)
    ohne = dateien.lege_an(chef, nummer, "kann.pdf", "application/pdf", b"x", "hochgeladen", unterschrift_feld=feld, noetig=False)
    assert not dateien.hole(chef, nummer, ohne)["unterschrift_noetig"]
    dateien.loesche(chef, nummer, ohne)
    assert dateien.liste(mitarbeiter, nummer) == [] and dateien.hole(mitarbeiter, nummer, formular_id) is None
    with pytest.raises(LookupError):
        dateien.lege_an(mitarbeiter, nummer, "fremd.pdf", "application/pdf", b"x", "hochgeladen")
    dateien.ersetze(chef, formular_id, b"unterschrieben", unterschrieben=True)
    datei = dateien.hole(chef, nummer, formular_id)
    assert (bytes(datei["daten"]), bytes(datei["original"]), datei["unterschrieben"], datei["formular"]["werte"]) == (
        b"unterschrieben", b"leer", True, {"f1": "Salem"})
    dateien.ersetze(chef, formular_id, b"neu gefuellt", unterschrieben=False, formular={"art": "flach", "werte": {"f1": "Tim"}})
    assert dateien.hole(chef, nummer, formular_id)["formular"]["werte"] == {"f1": "Tim"}
    dateien.ersetze(chef, formular_id, b"wieder", unterschrieben=True)
    assert dateien.hindernis(dateien.liste(chef, nummer)) == ""
    assert [(d["name"], bytes(d["daten"])) for d in dateien.zum_senden(chef, nummer)] == [("Einwilligung- Datenschutz.pdf", b"wieder"), ("Anhang", b"bild")]
    assert not dateien.loesche(mitarbeiter, nummer, foto) and dateien.loesche(chef, nummer, foto)
    dateien.loesche_alle(chef, nummer)
    assert dateien.liste(chef, nummer) == []


def test_grenzen(personen):
    chef = personen["nord_inhaber"]
    nummer = entwurf(chef)
    for zahl in range(dateien.HOECHSTENS_DATEIEN):
        dateien.lege_an(chef, nummer, f"{zahl}.txt", "text/plain", b"x", "hochgeladen")
    with pytest.raises(ValueError, match="Mehr als"):
        dateien.lege_an(chef, nummer, "zuviel.txt", "text/plain", b"x", "hochgeladen")
    assert "3 MB" in dateien.hindernis([{"name": "a", "unterschrift_noetig": False, "unterschrieben": False, "groesse": dateien.HOECHSTENS_BYTES + 1}])
    with pytest.raises(LookupError):
        dateien.lege_an(chef, uuid.uuid4(), "a.txt", "text/plain", b"x", "hochgeladen")


def test_verwerfen_loescht_die_dateien_mit(personen):
    chef = personen["nord_inhaber"]
    nummer = entwurf(chef)
    dateien.lege_an(chef, nummer, "a.txt", "text/plain", b"x", "hochgeladen")
    entwuerfe.schliesse_ab(chef, nummer, "verworfen")
    assert dateien.liste(chef, nummer) == []
