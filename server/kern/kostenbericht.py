"""Kostenrechnung pro Nutzer: Was hat die Sprache diesen Monat gekostet?

Liest über Firmengrenzen hinweg und ist deshalb nur für die Admin-Seite.
Grundlage sind die Protokoll-Einträge des Sprach-Dienstes.
"""

from datetime import date

from server.kern import kosten
from server.kern.datenbank import system_verbindung

ABFRAGE = """
SELECT f.name AS firma, k.name AS nutzer, k.email,
       count(*) FILTER (WHERE p.aktion = 'antwort') AS antworten,
       coalesce(sum((p.einzelheiten ->> 'minuten')::numeric) FILTER (WHERE p.aktion = 'gespraech'), 0) AS minuten,
       coalesce(sum(p.kosten_mikro), 0) AS summe,
       coalesce(sum((p.einzelheiten -> 'kosten' ->> 'denken')::numeric), 0) AS denken,
       coalesce(sum((p.einzelheiten -> 'kosten' ->> 'sprechen')::numeric), 0) AS sprechen,
       coalesce(sum((p.einzelheiten -> 'kosten' ->> 'verworfen')::numeric), 0) AS verworfen,
       coalesce(sum((p.einzelheiten -> 'kosten' ->> 'zuhoeren')::numeric), 0) AS zuhoeren,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY p.dauer_ms) FILTER (WHERE p.aktion = 'antwort') AS antwortzeit_ms
FROM protokoll p
JOIN firmen f ON f.id = p.firma_id
LEFT JOIN konten k ON k.id = p.konto_id
WHERE p.modul = 'sprache' AND p.aktion IN ('antwort', 'gespraech') AND p.zeit >= %s
GROUP BY f.name, k.name, k.email
ORDER BY summe DESC
"""
TEILE = ("denken", "sprechen", "zuhoeren", "verworfen")


def _je(summe: float, menge: float) -> float | None:
    return round(summe / menge) if menge else None


def bericht(heute: date | None = None) -> dict:
    """Kosten je Nutzer im laufenden Monat, dazu die Summe und die Preisliste."""
    monat = (heute or date.today()).replace(day=1)
    with system_verbindung() as verbindung:
        zeilen = verbindung.execute(ABFRAGE, (monat,)).fetchall()
    nutzer = []
    for zeile in zeilen:
        minuten, summe = float(zeile["minuten"]), int(zeile["summe"])
        nutzer.append({
            "firma": zeile["firma"], "nutzer": zeile["nutzer"] or "unbekannt", "email": zeile["email"],
            "antworten": zeile["antworten"], "minuten": round(minuten, 2), "summe": summe,
            "teile": {teil: round(float(zeile[teil])) for teil in TEILE},
            "je_minute": _je(summe, minuten), "je_antwort": _je(summe, zeile["antworten"]),
            "antwortzeit_ms": None if zeile["antwortzeit_ms"] is None else round(zeile["antwortzeit_ms"]),
        })
    minuten = sum(n["minuten"] for n in nutzer)
    summe = sum(n["summe"] for n in nutzer)
    antworten = sum(n["antworten"] for n in nutzer)
    return {
        "monat": monat, "nutzer": nutzer, "preise": kosten.preisliste(),
        "gesamt": {
            "antworten": antworten, "minuten": round(minuten, 2), "summe": summe,
            "teile": {teil: sum(n["teile"][teil] for n in nutzer) for teil in TEILE},
            "je_minute": _je(summe, minuten), "je_antwort": _je(summe, antworten),
        },
    }
