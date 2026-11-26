import io

import pdfplumber
from pypdf import PdfReader

from server.post import formular
from tests.post.pdfs import einwilligung, mit_feldern, unterschrift_png


def text_von(daten: bytes) -> str:
    with pdfplumber.open(io.BytesIO(daten)) as pdf:
        return pdf.pages[0].extract_text()


def test_flaches_formular_wird_erkannt_mit_unterschriftsfeld():
    befund = formular.untersuche(einwilligung())
    assert befund["art"] == "flach"
    assert [feld["bezeichnung"] for feld in befund["felder"]] == ["Datum", "Vorname", "Nachname"]
    unterschrift = befund["unterschrift"]
    assert unterschrift["seite"] == 0 and unterschrift["x0"] == 72 and unterschrift["x1"] == 300
    assert unterschrift["bottom"] < 842 - 488 and unterschrift["bottom"] - unterschrift["top"] > 30      # über der Linie


def test_flaches_formular_ausfuellen_und_unterschreiben():
    daten, befund = einwilligung(), formular.untersuche(einwilligung())
    ids = {feld["bezeichnung"]: feld["id"] for feld in befund["felder"]}
    gefuellt = formular.fuelle(daten, befund, {ids["Datum"]: "27.11.2026", ids["Vorname"]: "Salem", ids["Nachname"]: "Rmeihi", "f99": "x", ids["Datum"] + "x": ""})
    text = text_von(gefuellt)
    assert "Datum: 27.11.2026" in text and "Vorname: Salem" in text and "Nachname: Rmeihi" in text
    unterschrieben = formular.unterschreibe(gefuellt, befund["unterschrift"], unterschrift_png())
    with pdfplumber.open(io.BytesIO(unterschrieben)) as pdf:
        bilder = pdf.pages[0].images
    assert len(bilder) == 1 and bilder[0]["x0"] >= 72 and bilder[0]["x1"] <= 300.5
    assert formular.seitenzahl(unterschrieben) == 1


def test_lange_werte_werden_kleiner_geschrieben():
    daten, befund = einwilligung(), formular.untersuche(einwilligung())
    feld = befund["felder"][1]
    gefuellt = formular.fuelle(daten, befund, {feld["id"]: "Ein sehr langer Vorname, der eigentlich nicht in das Feld passen würde " * 2})
    assert "Ein sehr langer Vorname" in text_von(gefuellt)


def test_echte_formularfelder_werden_befuellt():
    daten = mit_feldern()
    befund = formular.untersuche(daten)
    assert befund["art"] == "felder" and [feld["id"] for feld in befund["felder"]] == ["Name", "Ort"]
    assert befund["unterschrift"]["x0"] == 100 and befund["unterschrift"]["bottom"] == 842 - 560
    gefuellt = formular.fuelle(daten, befund, {"Name": "Salem Rmeihi", "Ort": "Hamburg", "Fremd": "x"})
    werte = {name: feld.get("/V") for name, feld in PdfReader(io.BytesIO(gefuellt)).get_fields().items()}
    assert werte["Name"] == "Salem Rmeihi" and werte["Ort"] == "Hamburg"


def test_unlesbares_und_formular_ohne_felder():
    assert formular.untersuche(b"kein pdf")["art"] == "unlesbar" and formular.seitenzahl(b"kein pdf") == 0
    from reportlab.pdfgen import canvas

    puffer = io.BytesIO()
    c = canvas.Canvas(puffer)
    c.drawString(72, 700, "Nur ein Brief ohne Felder.")
    c.save()
    assert formular.untersuche(puffer.getvalue()) == {"art": "keins", "felder": [], "unterschrift": None}


def test_vorschau_ist_ein_bild():
    bild = formular.vorschau(einwilligung(), seite=5)
    assert bild[:8] == b"\x89PNG\r\n\x1a\n" and len(bild) > 5000


def test_unterschrift_an_getippter_stelle():
    daten = einwilligung()
    assert formular.seitengroesse(daten, 0) == (595, 842)
    feld = formular.feld_an_stelle(daten, 0, 0.5, 0.5)
    assert feld == {"seite": 0, "x0": 197.5, "x1": 397.5, "top": 396.0, "bottom": 446.0}
    rand = formular.feld_an_stelle(daten, 0, 1.4, -1)                     # nie über den Rand hinaus
    assert rand["x1"] == 595 and rand["top"] == 0
