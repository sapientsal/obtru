"""Beispiel-Formulare für die Tests, erzeugt wie echte Formulare."""

import io

from pypdf import PdfWriter
from pypdf.generic import ArrayObject, DictionaryObject, FloatObject, NameObject, NumberObject, TextStringObject
from reportlab.pdfgen import canvas


def einwilligung() -> bytes:
    """Ein flaches Formular wie das der Vertriebsagentur: Beschriftungen, eine Linie, darunter „Unterschrift“."""
    puffer = io.BytesIO()
    c = canvas.Canvas(puffer, pagesize=(595, 842))
    c.setFont("Helvetica-Bold", 11)
    c.drawString(72, 780, "Einwilligungserklärung für den Datenschutz")
    c.setFont("Helvetica", 10)
    c.drawString(72, 750, "Zum Zweck der eindeutigen Identifikation unserer Vertriebspartner ...")
    c.drawString(72, 640, "Datum:")
    c.drawString(72, 600, "Vorname:")
    c.drawString(72, 560, "Nachname:")
    c.line(72, 500, 300, 500)
    c.drawString(72, 488, "Unterschrift")
    c.save()
    return puffer.getvalue()


def mit_feldern() -> bytes:
    """Ein Formular mit echten Formularfeldern: Name, Ort, und ein Unterschriftsfeld."""
    schreiber = PdfWriter()
    seite = schreiber.add_blank_page(595, 842)
    felder = ArrayObject()
    for name, art, rechteck in (("Name", "/Tx", (100, 700, 300, 720)), ("Ort", "/Tx", (100, 660, 300, 680)),
                                ("Unterschrift", "/Sig", (100, 560, 300, 600))):
        feld = DictionaryObject({
            NameObject("/Type"): NameObject("/Annot"), NameObject("/Subtype"): NameObject("/Widget"),
            NameObject("/FT"): NameObject(art), NameObject("/T"): TextStringObject(name),
            NameObject("/Rect"): ArrayObject([FloatObject(z) for z in rechteck]), NameObject("/F"): NumberObject(4),
            NameObject("/V"): TextStringObject(""),
        })
        felder.append(schreiber._add_object(feld))
    seite[NameObject("/Annots")] = felder
    schreiber._root_object[NameObject("/AcroForm")] = DictionaryObject({NameObject("/Fields"): ArrayObject(list(felder))})
    puffer = io.BytesIO()
    schreiber.write(puffer)
    return puffer.getvalue()


def unterschrift_png() -> bytes:
    from PIL import Image, ImageDraw

    bild = Image.new("RGBA", (300, 100), (255, 255, 255, 0))
    ImageDraw.Draw(bild).line([(10, 80), (80, 20), (150, 70), (290, 30)], fill=(20, 20, 120, 255), width=4)
    puffer = io.BytesIO()
    bild.save(puffer, format="PNG")
    return puffer.getvalue()
