# 024 Bereich Vertrieb: Kennzahlen aus dem CRM mit Verlauf

**Entschieden (28.11.2026, Salem):** Etappe 5, Scheibe 3 wird der Bereich
Vertrieb in vier Teilen (Plan in `docs/etappe5.md`). Salems Antworten:
- Kennzahlen: Verträge gestern, diese Woche, im Monat, Umsatz und Marge im
  Monat, freie Gebiete, Verträge zum Prüfen.
- Monatsziel: das Ziel der Agentur, das die Vertriebspartner selbst im CRM
  eingegeben haben. Obtru liest es aus dem CRM.
- Briefing zu einer frei einstellbaren Uhrzeit, vorgelesen beim Öffnen der
  App und als Karte.
- Wer es sieht: auf meine Empfehlung erst nur Salem. Teamleiter nach der
  Absicherung, ohne Auswertungen über einzelne Vertriebler.

**3a gebaut:** eigenes Modul `vertrieb`. Aus den Seiten, die `portale` im
Hintergrund abholt, zieht der Arbeitskopf höchstens alle drei Stunden die
Kennzahlen heraus, nur was wörtlich dasteht, jeweils mit dem Tag, der Woche
oder dem Monat, für den die Zahl gilt. Gespeichert wird je Person, der neueste
Stand für denselben Zeitraum gilt. Team-, Auftraggeber- und Vergleichszahlen
werden nicht als Gesamtzahl übernommen. Eine Probe mit den Texten der echten
Umsatz-Seite prüft das gegen das echte Modell (nur Test-Umgebung).
