"""Kostenrechnung: aus gezähltem Verbrauch und der Preisliste werden Kosten.

Gerechnet wird in Millionstel US-Dollar ("mikro"), weil eine einzelne Antwort
nur Bruchteile eines Cents kostet. 1.000.000 mikro = 1 Dollar.
"""

import tomllib
from functools import lru_cache
from pathlib import Path

PREISDATEI = Path(__file__).with_name("preise.toml")
MIKRO = 1_000_000


@lru_cache(maxsize=1)
def preise() -> dict:
    return tomllib.loads(PREISDATEI.read_text(encoding="utf-8"))


def preisliste() -> list[dict]:
    """Die Preisliste als flache Liste, für die Anzeige."""
    return [
        {"art": art, "modell": modell, **werte}
        for art, modelle in preise().items()
        for modell, werte in modelle.items()
    ]


def kosten_denken(zaehler: dict) -> float | None:
    """Kosten eines Aufrufs des Textmodells. None, wenn der Preis fehlt."""
    preis = preise()["denken"].get(zaehler.get("modell", ""))
    if preis is None:
        return None
    # Dollar je 1 Million Token ist dasselbe wie mikro je Token.
    return sum(zaehler.get(feld, 0) * preis.get(feld, 0)
               for feld in ("eingabe", "ausgabe", "cache_gelesen", "cache_geschrieben"))


def kosten_sprechen(zaehler: dict) -> float | None:
    preis = preise()["sprechen"].get(zaehler.get("modell", ""))
    if preis is None:
        return None
    return zaehler.get("zeichen", 0) / 1000 * preis["je_1000_zeichen"] * MIKRO


def kosten_zuhoeren(modell: str, minuten: float) -> float | None:
    preis = preise()["zuhoeren"].get(modell)
    return None if preis is None else minuten * preis["je_minute"] * MIKRO


def berechne(verbrauch: dict, verworfen: list[dict] | None = None) -> dict:
    """Kosten einer Antwort, aufgeteilt nach Denken, Sprechen und Verworfenem.

    verworfen: vorbereitete Antworten, die nicht gebraucht wurden. Sie kosten trotzdem.
    """
    ohne_preis: set[str] = set()

    def teil(zaehler: dict | None, rechner) -> float:
        if not zaehler:
            return 0.0
        betrag = rechner(zaehler)
        if betrag is None:
            ohne_preis.add(zaehler.get("modell") or "unbekannt")
            return 0.0
        return betrag

    denken = teil(verbrauch.get("denken"), kosten_denken)
    sprechen = teil(verbrauch.get("sprechen"), kosten_sprechen)
    umsonst = sum(teil(v.get("denken"), kosten_denken) + teil(v.get("sprechen"), kosten_sprechen)
                  for v in verworfen or [])
    return {
        "denken": round(denken), "sprechen": round(sprechen), "verworfen": round(umsonst),
        "summe": round(denken + sprechen + umsonst), "ohne_preis": sorted(ohne_preis),
    }
