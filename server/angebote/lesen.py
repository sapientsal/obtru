"""Angebotslisten lesen: Excel- oder CSV-Dateien mit Fahrzeugen, auch wenn jede Liste anders aufgebaut ist.

Die Kopfzeile wird gesucht (oft stehen leere Zeilen oder ein Logo darüber),
die Spalten werden über bekannte Namen erkannt, auf Deutsch und Englisch.
Eine Zeile ist entweder ein einzelnes Fahrzeug oder ein Posten mit Stückzahl.
"""

import csv
import io
import re
from datetime import date, datetime

SPALTEN = {
    "stueck": ("units", "stück", "stueck", "anzahl", "menge", "qty", "quantity"),
    "fin": ("vin", "fin", "sample fin", "fahrgestellnummer", "chassis"),
    "marke": ("maker", "make", "marke", "hersteller", "brand"),
    "modell": ("model", "modell", "typ"),
    "km": ("mileage", "avg. mileage", "km", "kilometer", "laufleistung", "km-stand"),
    "erstzulassung": ("registration date", "avg registration date", "erstzulassung", "ez", "first registration"),
    "farbe": ("color", "colour", "farbe"),
    "kraftstoff": ("fuel", "kraftstoff", "antrieb"),
    "getriebe": ("transmission", "getriebe", "gearbox"),
    "land": ("country", "land", "herkunft", "standort"),
    "schaden": ("damage estimate", "schaden", "schadenschätzung"),
    "preis": ("price", "preis", "2trde price (net - excl. vat)", "netto", "net price"),
    "ausstattung": ("additional information", "specs", "ausstattung", "extras"),
    "bedingungen": ("terms", "bedingungen", "konditionen"),
    "gutachten": ("report", "sample report", "gutachten", "zustandsbericht"),
}
KOPF_MINDESTENS = 3
ZEILEN_HOECHSTENS = 2000


def _schluessel(kopf: str) -> str | None:
    text = " ".join(str(kopf or "").lower().split())
    for schluessel, namen in SPALTEN.items():
        if text in namen:
            return schluessel
    for schluessel, namen in SPALTEN.items():          # etwa „2trde Price (net - excl. VAT)“ oder „Preis netto €“
        if any(name in text for name in namen if len(name) > 3):
            return schluessel
    return None


def _zahl(wert) -> float | None:
    if isinstance(wert, (int, float)):
        return float(wert)
    text = re.sub(r"[^\d,.\-]", "", str(wert or ""))
    if not text:
        return None
    if "," in text and "." in text:
        text = text.replace(".", "").replace(",", ".") if text.rfind(",") > text.rfind(".") else text.replace(",", "")
    elif "," in text:
        text = text.replace(",", ".") if len(text.split(",")[-1]) != 3 else text.replace(",", "")
    elif "." in text and (text.count(".") > 1 or len(text.split(".")[-1]) == 3):
        text = text.replace(".", "")                     # 27.800 oder 1.234.567: Punkte trennen Tausender
    try:
        return float(text)
    except ValueError:
        return None


def _jahr(wert) -> int | None:
    if isinstance(wert, (datetime, date)):
        return wert.year
    treffer = re.search(r"(19|20)\d{2}", str(wert or ""))
    return int(treffer.group()) if treffer else None


def zeilen_aus(daten: bytes, name: str) -> list[list]:
    """Alle Zeilen der ersten Tabelle, als Listen von Werten."""
    if name.lower().endswith(".csv"):
        text = daten.decode("utf-8-sig", "replace")
        trenner = ";" if text.count(";") > text.count(",") else ","
        return [zeile for zeile in csv.reader(io.StringIO(text), delimiter=trenner)][:ZEILEN_HOECHSTENS + 50]
    if name.lower().endswith(".xls"):
        raise ValueError("Alte .xls-Dateien kann Obtru noch nicht lesen. Bitte als .xlsx speichern.")
    import openpyxl

    try:
        blatt = openpyxl.load_workbook(io.BytesIO(daten), read_only=True, data_only=True).worksheets[0]
    except Exception as fehler:
        raise ValueError("Diese Datei lässt sich nicht als Excel-Liste lesen") from fehler
    return [list(zeile) for _, zeile in zip(range(ZEILEN_HOECHSTENS + 50), blatt.iter_rows(values_only=True))]


def lies(daten: bytes, name: str) -> list[dict]:
    """Die Fahrzeuge einer Liste in einheitlicher Form. Wirft ValueError, wenn keine Fahrzeugliste darin steckt."""
    zeilen = zeilen_aus(daten, name)
    for nr, zeile in enumerate(zeilen[:30]):
        spalten = {i: _schluessel(wert) for i, wert in enumerate(zeile) if wert is not None and str(wert).strip()}
        erkannt = {i: s for i, s in spalten.items() if s}
        if len(set(erkannt.values())) >= KOPF_MINDESTENS and ("modell" in erkannt.values() or "marke" in erkannt.values()):
            break
    else:
        raise ValueError("In dieser Datei finde ich keine Fahrzeugliste (keine Spalten wie Marke, Modell, Preis)")
    fahrzeuge = []
    for zeile in zeilen[nr + 1:nr + 1 + ZEILEN_HOECHSTENS]:
        werte = {s: zeile[i] for i, s in erkannt.items() if i < len(zeile) and zeile[i] is not None and str(zeile[i]).strip()}
        if not werte.get("modell") and not werte.get("marke"):
            continue
        fahrzeug = {s: str(w).strip()[:200] for s, w in werte.items() if s not in ("stueck", "km", "preis", "schaden", "erstzulassung")}
        fahrzeug["stueck"] = int(_zahl(werte.get("stueck")) or 1)
        for s in ("km", "preis", "schaden"):
            if (z := _zahl(werte.get(s))) is not None:
                fahrzeug[s] = z
        if (jahr := _jahr(werte.get("erstzulassung"))) is not None:
            fahrzeug["jahr"] = jahr
        fahrzeuge.append(fahrzeug)
    if not fahrzeuge:
        raise ValueError("Die Liste hat Spalten, aber keine Fahrzeuge")
    return fahrzeuge


def kalenderwoche(name: str) -> int | None:
    treffer = re.search(r"kw[_\s-]?(\d{1,2})", name, re.IGNORECASE)
    return int(treffer.group(1)) if treffer and 1 <= int(treffer.group(1)) <= 53 else None


def fasse_zusammen(fahrzeuge: list[dict], name: str) -> dict:
    """Der Überblick über eine Liste: Marken, Modelle, Stück, Preise, Länder und mehr."""
    def zaehle(feld: str) -> dict[str, int]:
        ergebnis: dict[str, int] = {}
        for f in fahrzeuge:
            if f.get(feld):
                ergebnis[f[feld]] = ergebnis.get(f[feld], 0) + f["stueck"]
        return dict(sorted(ergebnis.items(), key=lambda paar: -paar[1])[:8])

    preise = [f["preis"] for f in fahrzeuge if f.get("preis")]
    kms = [f["km"] for f in fahrzeuge if f.get("km")]
    jahre = [f["jahr"] for f in fahrzeuge if f.get("jahr")]
    return {"stueck": sum(f["stueck"] for f in fahrzeuge), "zeilen": len(fahrzeuge), "kw": kalenderwoche(name),
            "marken": zaehle("marke"), "modelle": zaehle("modell"), "kraftstoff": zaehle("kraftstoff"), "getriebe": zaehle("getriebe"),
            "laender": zaehle("land"), "preis_von": min(preise) if preise else None, "preis_bis": max(preise) if preise else None,
            "km_von": min(kms) if kms else None, "km_bis": max(kms) if kms else None,
            "jahr_von": min(jahre) if jahre else None, "jahr_bis": max(jahre) if jahre else None}
