"""PDF-Formulare verstehen, ausfüllen und unterschreiben lassen.

Zwei Arten von Formularen:
- mit echten Formularfeldern: die Felder werden direkt befüllt.
- flach (nur Beschriftungen wie „Vorname:“ mit Platz daneben): der Text wird
  an die richtige Stelle geschrieben. Die Stellen findet das Programm, nicht
  die KI. Die KI sagt nur, welcher Wert in welches Feld gehört.

Die Unterschrift leistet immer der Mensch selbst: Er zeichnet sie in Obtru,
das Programm setzt sie in das Feld „Unterschrift“. Sie wird nicht gespeichert.
"""

import io
import re

import pdfplumber
import pypdfium2
from pypdf import PdfReader, PdfWriter
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

UNTERSCHRIFT = re.compile(r"^(unterschrift|signature)", re.IGNORECASE)
MIN_FREI = 50            # so viel Platz (in Punkt) muss rechts einer Beschriftung frei sein
MAX_SEITEN = 6
SCHRIFT = "Helvetica"


def _woerter_je_zeile(seite) -> list[list[dict]]:
    woerter = seite.extract_words(keep_blank_chars=False, x_tolerance=2, y_tolerance=2)
    zeilen: dict[int, list[dict]] = {}
    for wort in woerter:
        zeilen.setdefault(round(wort["bottom"] / 3), []).append(wort)
    return [sorted(zeile, key=lambda w: w["x0"]) for _, zeile in sorted(zeilen.items())]


def _linie_ueber(seite, wort: dict) -> dict | None:
    """Eine waagrechte Linie knapp über einem Wort, auf der unterschrieben wird."""
    kandidaten = [linie for linie in seite.lines + seite.rects
                  if abs(linie["top"] - linie["bottom"]) < 3 and linie["x1"] - linie["x0"] > 60
                  and 0 <= wort["top"] - linie["bottom"] < 30 and linie["x0"] - 5 <= wort["x0"] <= linie["x1"]]
    return max(kandidaten, key=lambda linie: linie["bottom"]) if kandidaten else None


def _felder_flach(pdf) -> tuple[list[dict], dict | None]:
    felder: list[dict] = []
    unterschrift = None
    for nr, seite in enumerate(pdf.pages[:MAX_SEITEN]):
        for zeile in _woerter_je_zeile(seite):
            beginn = 0
            for pos, wort in enumerate(zeile):
                text = wort["text"]
                if UNTERSCHRIFT.match(text) and unterschrift is None:
                    linie = _linie_ueber(seite, wort)
                    if text.endswith(":") and pos == len(zeile) - 1:
                        unterschrift = {"seite": nr, "x0": wort["x1"] + 6, "x1": min(wort["x1"] + 220, seite.width - 20),
                                        "top": wort["top"] - 28, "bottom": wort["bottom"] + 2}
                    elif linie:
                        unterschrift = {"seite": nr, "x0": linie["x0"], "x1": linie["x1"], "top": linie["top"] - 42, "bottom": linie["top"] - 1}
                    else:
                        unterschrift = {"seite": nr, "x0": wort["x0"], "x1": wort["x0"] + 200, "top": wort["top"] - 44, "bottom": wort["top"] - 2}
                    beginn = pos + 1
                    continue
                if not text.endswith(":"):
                    continue
                beschriftung = " ".join(w["text"] for w in zeile[beginn:pos + 1]).rstrip(":").strip()
                beginn = pos + 1
                rechts = zeile[pos + 1]["x0"] if pos + 1 < len(zeile) else seite.width - 30
                if not beschriftung or len(beschriftung) > 40 or rechts - wort["x1"] < MIN_FREI:
                    continue
                felder.append({"id": f"f{len(felder) + 1}", "bezeichnung": beschriftung, "seite": nr,
                               "x": wort["x1"] + 6, "bottom": wort["bottom"], "breite": rechts - wort["x1"] - 12})
    return felder, unterschrift


def _felder_echt(leser: PdfReader) -> tuple[list[dict], dict | None]:
    felder: list[dict] = []
    unterschrift = None
    for nr, seite in enumerate(leser.pages[:MAX_SEITEN]):
        hoehe = float(seite.mediabox.height)
        for anmerkung in seite.get("/Annots") or []:
            feld = anmerkung.get_object()
            if feld.get("/Subtype") != "/Widget" or not feld.get("/T"):
                continue
            name, art = str(feld["/T"]), feld.get("/FT") or (feld.get("/Parent") or {}).get("/FT")
            x0, y0, x1, y1 = (float(wert) for wert in feld["/Rect"])
            if art == "/Sig" or UNTERSCHRIFT.match(name):
                unterschrift = unterschrift or {"seite": nr, "x0": x0, "x1": x1, "top": hoehe - y1, "bottom": hoehe - y0}
            elif art == "/Tx":
                felder.append({"id": name, "bezeichnung": str(feld.get("/TU") or name), "seite": nr})
    return felder, unterschrift


def untersuche(daten: bytes) -> dict:
    """Findet die ausfüllbaren Felder und das Unterschriftsfeld. art: felder, flach, keins oder unlesbar."""
    try:
        leser = PdfReader(io.BytesIO(daten))
        if leser.is_encrypted:
            return {"art": "unlesbar", "felder": [], "unterschrift": None}
        felder, unterschrift = _felder_echt(leser)
        if felder:
            return {"art": "felder", "felder": felder, "unterschrift": unterschrift}
        with pdfplumber.open(io.BytesIO(daten)) as pdf:
            felder, unterschrift = _felder_flach(pdf)
    except Exception:
        return {"art": "unlesbar", "felder": [], "unterschrift": None}
    return {"art": "flach" if felder else "keins", "felder": felder, "unterschrift": unterschrift}


def _ueberlagere(daten: bytes, zeichne) -> bytes:
    """Legt auf jede Seite eine Schicht, die zeichne(c, seite_nr, breite, hoehe) bemalt."""
    leser = PdfReader(io.BytesIO(daten))
    schreiber = PdfWriter(clone_from=leser)
    for nr, seite in enumerate(schreiber.pages):
        breite, hoehe = float(seite.mediabox.width), float(seite.mediabox.height)
        puffer = io.BytesIO()
        c = canvas.Canvas(puffer, pagesize=(breite, hoehe))
        if zeichne(c, nr, breite, hoehe):
            c.save()
            seite.merge_page(PdfReader(puffer).pages[0])
    ausgabe = io.BytesIO()
    schreiber.write(ausgabe)
    return ausgabe.getvalue()


def fuelle(daten: bytes, befund: dict, werte: dict[str, str]) -> bytes:
    """Trägt die Werte ein. werte: Feld-id -> Text. Unbekannte Felder und leere Werte werden übergangen."""
    werte = {feld: " ".join(str(wert).split()) for feld, wert in werte.items() if str(wert).strip()}
    if befund["art"] == "felder":
        schreiber = PdfWriter(clone_from=PdfReader(io.BytesIO(daten)))
        bekannt = {feld["id"] for feld in befund["felder"]}
        for seite in schreiber.pages:
            schreiber.update_page_form_field_values(seite, {k: v for k, v in werte.items() if k in bekannt}, auto_regenerate=False)
        schreiber.set_need_appearances_writer(True)
        ausgabe = io.BytesIO()
        schreiber.write(ausgabe)
        return ausgabe.getvalue()
    felder = {feld["id"]: feld for feld in befund["felder"]}

    def zeichne(c, nr: int, breite: float, hoehe: float) -> bool:
        gemalt = False
        for feld_id, wert in werte.items():
            feld = felder.get(feld_id)
            if feld is None or feld["seite"] != nr:
                continue
            groesse = 10.0
            while groesse > 6 and c.stringWidth(wert, SCHRIFT, groesse) > feld["breite"]:
                groesse -= 0.5
            c.setFont(SCHRIFT, groesse)
            c.drawString(feld["x"], hoehe - feld["bottom"] + 1, wert)
            gemalt = True
        return gemalt

    return _ueberlagere(daten, zeichne)


def unterschreibe(daten: bytes, feld: dict, bild_png: bytes) -> bytes:
    """Setzt die gezeichnete Unterschrift in das Unterschriftsfeld, im richtigen Seitenverhältnis."""
    bild = ImageReader(io.BytesIO(bild_png))
    bild_breite, bild_hoehe = bild.getSize()
    feld_breite, feld_hoehe = feld["x1"] - feld["x0"], feld["bottom"] - feld["top"]
    faktor = min(feld_breite / bild_breite, feld_hoehe / bild_hoehe)

    def zeichne(c, nr: int, breite: float, hoehe: float) -> bool:
        if nr != feld["seite"]:
            return False
        c.drawImage(bild, feld["x0"], hoehe - feld["bottom"], bild_breite * faktor, bild_hoehe * faktor, mask="auto")
        return True

    return _ueberlagere(daten, zeichne)


def vorschau(daten: bytes, seite: int = 0, massstab: float = 1.6) -> bytes:
    """Eine Seite als PNG-Bild, zum Prüfen vor dem Senden."""
    dokument = pypdfium2.PdfDocument(daten)
    try:
        seite = max(0, min(seite, len(dokument) - 1))
        bild = dokument[seite].render(scale=massstab).to_pil()
        puffer = io.BytesIO()
        bild.save(puffer, format="PNG")
        return puffer.getvalue()
    finally:
        dokument.close()


def seitenzahl(daten: bytes) -> int:
    try:
        return len(PdfReader(io.BytesIO(daten)).pages)
    except Exception:
        return 0


def seitengroesse(daten: bytes, seite: int) -> tuple[float, float]:
    seite_ = PdfReader(io.BytesIO(daten)).pages[seite]
    return float(seite_.mediabox.width), float(seite_.mediabox.height)


def feld_an_stelle(daten: bytes, seite: int, x: float, y: float) -> dict:
    """Ein Unterschriftsfeld um die Stelle, auf die die Person in der Vorschau getippt hat. x, y von 0 bis 1, von oben links."""
    breite, hoehe = seitengroesse(daten, seite)
    mitte_x, mitte_y = min(max(x, 0), 1) * breite, min(max(y, 0), 1) * hoehe
    feld_breite, feld_hoehe = min(200.0, breite * 0.4), 50.0
    x0 = min(max(mitte_x - feld_breite / 2, 0), breite - feld_breite)
    top = min(max(mitte_y - feld_hoehe / 2, 0), hoehe - feld_hoehe)
    return {"seite": seite, "x0": x0, "x1": x0 + feld_breite, "top": top, "bottom": top + feld_hoehe}
