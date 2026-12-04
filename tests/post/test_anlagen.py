import io

import pdfplumber
import pytest

from server.post import anlagen, dateien, entwuerfe
from server.post.schreiben import Ausfuellung, Feldwert
from tests.post.pdfs import einwilligung, mit_feldern, unterschrift_png


def entwurf(konto):
    nummer = entwuerfe.lege_an(konto, "x", None, ["a@b.de"], "")
    entwuerfe.ist_fertig(konto, nummer, "Hi", "Hallo", [])
    return nummer


def text(daten):
    with pdfplumber.open(io.BytesIO(bytes(daten))) as pdf:
        return pdf.pages[0].extract_text()


def bilder(daten):
    with pdfplumber.open(io.BytesIO(bytes(daten))) as pdf:
        return pdf.pages[0].images


def brief_ohne_felder():
    from reportlab.pdfgen import canvas

    puffer = io.BytesIO()
    c = canvas.Canvas(puffer)
    c.drawString(72, 700, "Ein Brief ohne Felder.")
    c.save()
    return puffer.getvalue()


def test_art_aus_typ_oder_endung():
    assert anlagen.art_von("Formular.PDF", "application/octet-stream") == "application/pdf"
    assert anlagen.art_von("foto.jpg", "") == "image/jpeg" and anlagen.art_von("x", "") == "application/octet-stream"
    assert anlagen.art_von("a.pdf", "Text/Plain; charset=utf-8") == "text/plain"
    assert anlagen.befund_fuer(b"bild", "image/png") is None and anlagen.befund_fuer(einwilligung(), "application/pdf")["seiten"] == 1


def test_beilegen_nimmt_nur_echte_felder_und_jedes_formular_einmal(personen):
    chef = personen["nord_inhaber"]
    nummer = entwurf(chef)
    daten = einwilligung()
    beilagen = [{"name": "Einwilligung.pdf", "typ": "application/pdf", "daten": daten, "befund": anlagen.befund_fuer(daten, "application/pdf")},
                {"name": "Foto.png", "typ": "image/png", "daten": b"bild", "befund": None}]
    vorname = beilagen[0]["befund"]["felder"][1]["id"]
    namen = anlagen.lege_bei(chef, nummer, beilagen, [
        Ausfuellung(nr=0, werte=[Feldwert(feld_id=vorname, wert=" Salem "), Feldwert(feld_id="f1", wert="  "), Feldwert(feld_id="zz", wert="x")]),
        Ausfuellung(nr=0, werte=[]), Ausfuellung(nr=1, werte=[]), Ausfuellung(nr=-1, werte=[])])
    assert namen == ["Einwilligung.pdf"]
    datei = dateien.liste(chef, nummer)[0]
    assert datei["formular"]["werte"] == {vorname: "Salem"} and datei["unterschrift_noetig"] and "Vorname: Salem" in text(dateien.hole(chef, nummer, datei["id"])["daten"])


def test_werte_aendern_und_unterschreiben(personen):
    chef = personen["nord_inhaber"]
    nummer = entwurf(chef)
    daten = einwilligung()
    befund = anlagen.befund_fuer(daten, "application/pdf")
    anlagen.lege_bei(chef, nummer, [{"name": "E.pdf", "typ": "application/pdf", "daten": daten, "befund": befund}],
                     [Ausfuellung(nr=0, werte=[Feldwert(feld_id="f2", wert="Salem")])])
    datei_id = dateien.liste(chef, nummer)[0]["id"]
    anlagen.unterschreibe(chef, nummer, datei_id, unterschrift_png())
    assert dateien.hole(chef, nummer, datei_id)["unterschrieben"]
    anlagen.unterschreibe(chef, nummer, datei_id, unterschrift_png())                 # neu unterschreiben: nur eine Unterschrift
    assert len(bilder(dateien.hole(chef, nummer, datei_id)["daten"])) == 1
    assert anlagen.fuelle_neu(chef, nummer, datei_id, {"f2": "Tim", "f3": " Rmeihi ", "fremd": "x"}) == {"f2": "Tim", "f3": "Rmeihi"}
    datei = dateien.hole(chef, nummer, datei_id)
    assert not datei["unterschrieben"] and bilder(datei["daten"]) == [] and "Vorname: Tim" in text(datei["daten"])
    with pytest.raises(LookupError):
        anlagen.fuelle_neu(personen["nord_mitarbeiter"], nummer, datei_id, {})


def test_eigene_dateien_anhaengen_und_an_getippter_stelle_unterschreiben(personen):
    chef = personen["nord_inhaber"]
    nummer = entwurf(chef)
    brief = anlagen.haenge_an(chef, nummer, "Vollmacht.pdf", "application/octet-stream", mit_feldern(), "hochgeladen")
    datei = dateien.hole(chef, nummer, brief)
    assert (datei["typ"], datei["unterschrift_noetig"], datei["formular"]["art"]) == ("application/pdf", False, "felder")
    anlagen.unterschreibe(chef, nummer, brief, unterschrift_png(), {"seite": 0, "x": 0.5, "y": 0.9})
    bild = bilder(dateien.hole(chef, nummer, brief)["daten"])[0]
    assert 197 <= bild["x0"] and bild["x1"] <= 398 and bild["top"] > 700
    foto = anlagen.haenge_an(chef, nummer, "Ausweis.jpg", "image/jpeg", b"\xff\xd8bild", "hochgeladen")
    with pytest.raises(ValueError, match="PDF"):
        anlagen.unterschreibe(chef, nummer, foto, unterschrift_png())
    with pytest.raises(ValueError, match="kein Formular"):
        anlagen.fuelle_neu(chef, nummer, foto, {})
    with pytest.raises(ValueError, match="leer"):
        anlagen.haenge_an(chef, nummer, "a.txt", "text/plain", b"", "hochgeladen")
    with pytest.raises(ValueError, match="3 MB"):
        anlagen.haenge_an(chef, nummer, "a.txt", "text/plain", b"x" * (dateien.HOECHSTENS_BYTES + 1), "hochgeladen")
    leer = anlagen.haenge_an(chef, nummer, "Brief.pdf", "application/pdf", brief_ohne_felder(), "hochgeladen")
    assert dateien.hole(chef, nummer, leer)["formular"]["art"] == "keins"
    with pytest.raises(ValueError, match="Tipp"):
        anlagen.unterschreibe(chef, nummer, leer, unterschrift_png())
    anlagen.unterschreibe(chef, nummer, leer, unterschrift_png(), {"seite": 0, "x": 0.3, "y": 0.8})
    assert dateien.hole(chef, nummer, leer)["unterschrieben"]


async def test_lesen_ohne_anhaenge_oder_zugang():
    assert await anlagen.lies("zu", None) == ([], [])
    beilagen, uebersicht = await anlagen.lies(None, {"fremd_id": "m", "anhaenge": [{"fremd_id": "a", "name": "x.pdf", "typ": "application/pdf", "groesse": 9}]})
    assert beilagen == [] and uebersicht == [{"datei": "x.pdf", "gelesen": False, "warum_nicht": "Kein Zugang zum Postfach"}]
