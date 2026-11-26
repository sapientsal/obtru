"""Verbrauch zählen und mit den Grenzen der Firma vergleichen."""

from datetime import date
from decimal import Decimal
from uuid import UUID

from server.kern.datenbank import firmen_verbindung

WARNUNG_AB = 0.8
MIKRO_JE_CENT = 10_000
ARTEN = ("sprachminuten", "ki_aufrufe", "kosten_cent")


def bewerte(wert: float, grenze: int | None) -> str:
    """frei, warnung (ab 80 %) oder erreicht."""
    if grenze is None:
        return "frei"
    if wert >= grenze:
        return "erreicht"
    return "warnung" if wert >= grenze * WARNUNG_AB else "frei"


def buche(firma_id: UUID, sprachminuten: float = 0, ki_aufrufe: int = 0, kosten_mikro: int = 0,
          heute: date | None = None) -> None:
    monat = (heute or date.today()).replace(day=1)
    with firmen_verbindung(firma_id) as verbindung:
        verbindung.execute(
            "INSERT INTO verbrauch AS v (firma_id, monat, sprachminuten, ki_aufrufe, kosten_mikro) "
            "VALUES (%s, %s, %s, %s, %s) ON CONFLICT (firma_id, monat) DO UPDATE SET "
            "sprachminuten = v.sprachminuten + EXCLUDED.sprachminuten, "
            "ki_aufrufe = v.ki_aufrufe + EXCLUDED.ki_aufrufe, "
            "kosten_mikro = v.kosten_mikro + EXCLUDED.kosten_mikro",
            (firma_id, monat, Decimal(str(sprachminuten)), ki_aufrufe, kosten_mikro),
        )


def _wert(zeile: dict | None, art: str) -> float:
    """Kosten werden in mikro gespeichert und in Cent gemeldet."""
    if not zeile:
        return 0.0
    if art == "kosten_cent":
        return round(zeile["kosten_mikro"] / MIKRO_JE_CENT, 4)
    return float(zeile[art])


def stand(firma_id: UUID, heute: date | None = None) -> dict[str, dict]:
    """Je Art: bisheriger Verbrauch im Monat, Grenze und Bewertung."""
    monat = (heute or date.today()).replace(day=1)
    with firmen_verbindung(firma_id) as verbindung:
        firma = verbindung.execute("SELECT * FROM firmen").fetchone()
        zeile = verbindung.execute("SELECT * FROM verbrauch WHERE monat = %s", (monat,)).fetchone()
    ergebnis = {}
    for art in ARTEN:
        wert = _wert(zeile, art)
        grenze = firma[f"grenze_{art}"] if firma else None
        ergebnis[art] = {"wert": wert, "grenze": grenze, "bewertung": bewerte(wert, grenze)}
    return ergebnis


def grenze_erreicht(firma_id: UUID, art: str, heute: date | None = None) -> bool:
    return stand(firma_id, heute)[art]["bewertung"] == "erreicht"
