# 007 So werden Kosten gerechnet

**Entschieden:**
- Gezählt wird echter Verbrauch je Antwort: Token des Textmodells (laut
  Anbieter, nur nach Abbruch geschätzt), Zeichen für die Stimme, Minuten
  offener Verbindung fürs Zuhören.
- Vorbereitete Antworten, die verworfen wurden, zählen mit. Sie kosten Geld.
- Die Preise stehen in `server/kern/preise.toml`, in US-Dollar, weil die
  Anbieter so abrechnen. Ein Modell ohne Preis wird gemeldet, nicht mit null
  verschwiegen.
- Gespeichert wird in Millionstel Dollar (`kosten_mikro`), weil eine Antwort
  nur Bruchteile eines Cents kostet.
- Die Admin-Seite zeigt Kosten je Nutzer und Monat, die Aufteilung und eine
  Hochrechnung aus den gemessenen Kosten je Gesprächsminute.

**Noch offen:**
- Die Preise stammen aus einer Websuche vom 26.11.2026 und sind als
  ungeprüft markiert. Abgleich mit den Abrechnungen der Anbieter steht aus.
- Die Kostengrenze je Firma (`grenze_kosten_cent`) ist dadurch in US-Cent zu
  verstehen. Umrechnung in Euro kommt mit der Preisfindung in Etappe 6.
- Erfasst ist nur die Sprache. Mails, Briefing und nächtliche Abrufe kommen
  dazu, sobald es sie gibt.
