"""Prüft das Herausziehen der Kennzahlen an Texten wie aus dem echten CRM (Seite Umsatz, Gestern und Heute).

Läuft gegen das echte Modell und kostet ein paar Cent. Die Datenbank wird nicht berührt.
"""

from datetime import UTC, date, datetime

from server.vertrieb.erfassen import ziehe_heraus

HEUTE = date(2026, 11, 27)
GESTERN = """Umsatz
Heute Gestern Woche Monat
Gestern, 26. November
Verträge 15 -2
Umsatz Firma 2.776 € -244 €
Provision Vertrieb 1.669 € Vertriebler, Teamleiter, VL
Marge 1.107 € 40 % vom Umsatz
Vergleich mit letztem Donnerstag: 17 Verträge · 3.020 € Umsatz
3 Verträge DG: Provision wird noch ermittelt (BVM oder NVM)
1 Vertrag ohne Betrag vom Auftraggeber, bitte Tarif prüfen
Diese Woche Mo 16 Di 20 Mi 14 Do 15 Fr 2
Nach Auftraggeber: webcom 10 Verträge 1.960 € · 688 €; Deutsche Glasfaser 4 Verträge 816 € · 579 €
Nach Team: Team Daran Yildiz 4 Verträge 800 € · 258 €; Team Yahya Abbas 4 Verträge 800 € · 319 €"""
HEUTE_TEXT = """Umsatz
Heute Gestern Woche Monat
Heute, 27. November
Verträge 2 -9
Umsatz Firma 0 € -2.012 €
Provision Vertrieb 299 €
Marge -299 €
Vergleich mit letztem Freitag: 11 Verträge · 2.012 € Umsatz
2 Verträge ohne Betrag vom Auftraggeber, bitte Tarif prüfen
Nach Team: Team Andreas Zilic 2 Verträge 0 € · -299 €"""

ERWARTET = {("vertraege_tag", date(2026, 11, 26)): 15, ("umsatz_tag", date(2026, 11, 26)): 2776,
            ("vertraege_tag", date(2026, 11, 27)): 2, ("umsatz_tag", date(2026, 11, 27)): 0}
NIE = (4, 10, 800, 1960, 17, 3020, 11)            # Team-, Auftraggeber- und Vergleichszahlen dürfen nicht als Gesamtzahl auftauchen


async def pruefe() -> dict:
    geholt = datetime(2026, 11, 27, 9, 0, tzinfo=UTC)
    staende = [{"adresse": "https://crm/umsatz#obtru:Gestern", "titel": "Umsatz › Gestern", "text": GESTERN, "geholt_am": geholt},
               {"adresse": "https://crm/umsatz#obtru:Heute", "titel": "Umsatz › Heute", "text": HEUTE_TEXT, "geholt_am": geholt}]
    werte, verbrauch = await ziehe_heraus(staende, HEUTE)
    gefunden = {(w["schluessel"], w["tag"]): w["wert"] for w in werte}
    fehlt = [f"{s} {t}" for (s, t), wert in ERWARTET.items() if gefunden.get((s, t)) != wert]
    falsch = [f"{s} {t}: {wert}" for (s, t), wert in gefunden.items() if s.endswith(("_tag", "_woche")) and wert in NIE]
    return {"bestanden": not fehlt and not falsch, "fehlt": fehlt, "falsch": falsch,
            "gefunden": [f"{s} {t}: {wert}" for (s, t), wert in sorted(gefunden.items(), key=str)], "verbrauch": verbrauch}
