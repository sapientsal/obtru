# 034 Tägliches Briefing

**Stand:** 29.11.2026 · Schritt 3 aus Entscheidung 031 · 0.53.0

## Was gilt

- Jeden Morgen ab 6 Uhr (deutsche Zeit) schreibt Obtru für jede aktive Person
  ein Briefing. Öffnet jemand Obtru vorher, entsteht es beim Öffnen.
- **Branchenübergreifend:** Das Modul `server/briefing` kennt keine Branche.
  Jeder Bereich meldet in `server/app.py` eine Quelle an
  (`briefing.registriere_quelle(name, bereich, rang, lies)`). Eine Quelle gibt
  kurze fertige Sätze und die Fakten dazu zurück, oder nichts. Heute gibt es
  Quellen für Aufgaben, Meetings, Termine und Mails, Händler-Angebote,
  Hinweise und Agenten. Ein neuer Bereich, etwa eine andere Branche, bringt
  seine eigene Quelle mit, ohne das Briefing zu ändern.
- **Rang:** Was dein Ja braucht oder überfällig ist, kommt zuerst. Was nur gut
  zu wissen ist (was die Agenten über Nacht getan haben), kommt zuletzt.
- **Text:** Die KI schreibt aus den Fakten der Quellen höchstens 90 Wörter zum
  Vorlesen und erfindet nichts dazu. Ohne KI (Grenze erreicht, Anbieter
  gestört, Fehler) entsteht der Text aus den Sätzen der Quellen. Ein Briefing
  gibt es immer. Kosten wie beim Mitdenken: ein KI-Aufruf am Tag.
- **Anzeige:** oben auf der Übersicht. Ungehört mit goldenem Rand und
  „Vorlesen“, danach zwei Zeilen. „Im Einzelnen“ zeigt die Punkte nach
  Bereichen. „Neu schreiben“ höchstens einmal pro Minute.
- **Vorlesen:** öffnet das Gespräch mit der Bitte „Lies mir mein Briefing
  vor.“. Das Gespräch beginnt sofort, ohne noch auf den Kern zu tippen (das
  gilt jetzt für jede angetippte Frage). Der Gesprächskopf kennt das Briefing
  und kann danach auf Rückfragen eingehen.

## Noch nicht

- Briefing als Mitteilung aufs Handy: mit Schritt 4.
- Briefing nach Zeitblöcken des Tages: steht unter „Ideen für später“.
