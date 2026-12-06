# 037 Das Gedächtnis: auf das Niveau der stärksten Assistenten

**Stand:** 30.11.2026 · Schritt 6 aus Entscheidung 031

## Ausgangslage

Das Gedächtnis ist eine flache Liste kurzer Sätze (Person und Firma). Nach jedem
Gespräch pflegt der Arbeitskopf sie, und die ganze Liste geht in jedes
Gespräch. Es fehlen fünf Dinge:
- Zeit,
- ein durchsuchbares Archiv,
- Karten für Menschen und Firmen,
- Lernen aus Korrekturen,
- Aufräumen.

## Was wir übernehmen (Recherche, November 2026)

- **Mem0:** Fakten herausziehen und je Fakt entscheiden: neu, ändern, löschen
  oder nichts. Machen wir schon.
- **Zep/Graphiti:** Zeit an jedem Fakt. Widersprüche **lösen das Alte ab**
  (galt bis), statt es zu überschreiben.
- **Anthropic („Komponenten des Agenten-Gedächtnisses“) und Letta
  (Sleep-time):**
  - Unten ein durchsuchbares Protokoll, darüber Notizen, darüber ein kleiner
    Kern, der immer geladen wird.
  - Ein Hintergrundlauf („Träumen“) prüft und ordnet das Gedächtnis.
- **LangMem:** Lernen aus Rückmeldungen als Verhaltensregeln.
- **LongMemEval:** Prüfen nach Faktenabruf, Verknüpfen über Gespräche, Zeit,
  Änderungen und ehrlichem „weiß ich nicht“.
- **Foren und Erfahrungsberichte:**
  - Veraltete Erinnerungen sind schlimmer als keine.
  - Falsche Notizen werden geglaubt.
  - Fremder Text kann das Gedächtnis vergiften (OWASP).
  - Gegenmittel: Herkunft, Ablösen, strenges Schreiben, sichtbar und korrigierbar.

## Die Bausteine, in dieser Reihenfolge

1. **Zeit und Herkunft** (0.57.0):
   - Jeder Eintrag hat „gilt seit“, „galt bis“, „zuletzt bestätigt“ und eine
     Quelle.
   - Ändern löst ab, die frühere Fassung bleibt sichtbar.
   - „Gilt nicht mehr“ beendet einen Eintrag.
   - „Vergiss das“ löscht wirklich, samt früheren Fassungen.
   - Dazu ein erweiterter Prüfsatz.
2. **Lernen aus Korrekturen** (0.58.0):
   - Gemerkt werden geänderte und verworfene Mails, geänderte und verworfene
     Mails an Händler (auch Wünsche per Sprache), verschobene und abgelehnte
     Terminvorschläge, abgelehnte Aufgaben-Vorschläge. Sie stehen in
     `gedaechtnis_korrekturen` (90 Tage).
   - Ab drei neuen Korrekturen, sonst nachts um 3 Uhr, leitet der Arbeitskopf
     Lektionen ab (`gedaechtnis/lektionen.py`). Er braucht dafür ein klares
     Muster, eine einzelne Ausnahme reicht nicht.
   - Eine Lektion ist ein Eintrag der Art „lektion“ mit der Herkunft
     „korrektur“ und einer Quelle wie „Aus 3 Korrekturen (Mails an Händler)“.
     Sie ist sichtbar, änderbar und löschbar.
   - Wer schreibt oder plant, beachtet die Lektionen: Mails, Mails an Händler,
     Terminvorschläge und das Gespräch.
3. **Gesprächsarchiv mit Suche** (0.59.0):
   - Modul `server/archiv`. Jedes Gespräch, jedes Kennenlernen und jedes
     sortierte Meeting kommt im Wortlaut ins Archiv, dazu eine Kurzfassung der
     KI (Titel und ein bis zwei Sätze).
   - Die Suche ist die Volltextsuche von PostgreSQL auf Deutsch, sie findet
     auch Wortformen („Preislisten“ findet „Preisliste“).
   - Im Gespräch sagt der Gesprächskopf „Ich schaue in unseren früheren
     Gesprächen nach.“. Das Programm sucht die passenden Stellen mit Datum,
     und Obtru antwortet daraus oder sagt ehrlich, dass es nichts findet.
   - Im Gedächtnis gibt es den Reiter „Gespräche“: suchen, nachlesen,
     einzeln oder alle löschen. Wird ein Meeting gelöscht, verschwindet es
     auch aus dem Archiv.
   - Der Wortlaut bleibt 365 Tage. Die Einstellung je Firma folgt.
   - Später möglich: Suche nach Bedeutung (Vektoren) zusätzlich zur
     Wortsuche, wenn die Wortsuche nicht reicht.
4. **Karten für Menschen und Firmen** (0.60.0):
   - Modul `server/kontakte`: je Person ihre Karten. Jeder Fakt hat eine Art
     (offen, vereinbart, mag und mag nicht, gut zu wissen) und Zeit wie im
     Gedächtnis: ändern löst ab, beenden, vergessen.
   - Woher die Fakten kommen:
     - Aus jedem Gespräch, durch den Arbeitskopf. Was die Person sagt, gilt
       sofort.
     - Aus Mails als **Vorschlag**, der erst nach dem Ja gilt. Heute aus den
       Antworten der Händler.
     - Live aus den Bereichen (`kontakte.registriere_quelle`, verdrahtet in
       `server/app.py`). Heute liefern die Händler-Angebote Suchprofil,
       Ansprechpartner, letzte Mail und letzte Antwort. Diese Sätze werden
       nicht gespeichert.
   - Im Gespräch kennt Obtru die Namen (bis zu 80). Fragt die Person nach
     jemandem, sagt der Gesprächskopf „Ich schaue mir die Karte von NAME an.“,
     und das Programm holt die ganze Karte. So bleibt das Gespräch schnell.
   - Wer schreibt, nutzt die Karte: Mails an jemanden und Mails an Händler.
   - Im Gedächtnis gibt es den Reiter „Menschen“: suchen, Karte ansehen,
     Vorschläge annehmen, Fakten ändern, beenden, vergessen, Karte vergessen.
5. **Nächtliches Aufräumen** (0.76.0, siehe Nachtrag unten):
   - Ein Hintergrundlauf in der Nacht (wie `lektionen` um 3 Uhr, über
     `auftraege`), je Person und je Firma.
   - **Zusammenführen:** doppelte oder fast gleiche Einträge zu einem machen
     (das Ältere löst ab, Herkunft bleibt sichtbar).
   - **Widersprüche finden:** zwei Einträge, die nicht beide stimmen können.
     Ist klar, was neuer ist, löst das Neue ab; sonst wird gefragt.
   - **Gegen das Archiv prüfen:** Einträge mit dem Wortlaut im Gesprächsarchiv
     vergleichen (stimmt das so?), und Dauerhaftes aus dem Archiv übernehmen,
     **bevor** der Wortlaut nach 12 Monaten gelöscht wird.
   - **Veraltetes erkennen:** lange nicht bestätigt, oder abgelaufene Zeiträume.
   - **Unsicheres morgens im Briefing kurz abfragen** („Stimmt noch, dass …?“),
     wenige Fragen pro Tag; die Antwort per Sprache oder Knopf bestätigt,
     ändert oder beendet den Eintrag.
   - **Chronik je Monat:** eine kurze Zusammenfassung, was in dem Monat
     wichtig war; sie bleibt, solange jemand Kunde ist.
   - Nie still löschen: Was das Aufräumen ändert, ist sichtbar und
     rückgängig zu machen. Firmenwissen ändert es nur mit Bestätigung der
     Leitung. Alles im Protokoll.
6. **Messen:** Prüfsatz nach dem Vorbild von LongMemEval, vor und nach jedem
   Umbau: Faktenabruf, Verknüpfen über mehrere Gespräche, Zeitfragen
   („was galt im März?“), Änderungen (das Neue zählt) und ehrliches „weiß ich
   nicht“. Als feste Testfälle mit erwarteten Antworten, die Kosten werden
   mitgemessen.

Der Kern, der in jedes Gespräch geht, bleibt klein, damit die Sprache schnell
bleibt.

## Entscheidungen von Salem (30.11.2026)

- **Lernen von Kunden, beides:**
  - (a) Obtru lernt über die Kunden der Nutzer: Händler, Kontakte, Firmen.
  - (b) Obtru lernt über Firmen hinweg **nur, was niemandem gehört**: etwa die
    Aussprache von Marken oder Wörter, die die Spracherkennung oft falsch hört.
    Inhalte, Namen und Zahlen einer Firma sieht eine andere nie; das sichert
    schon die Datenbank (Zeilen-Regel je Firma). Gehört so in den Vertrag zur
    Auftragsverarbeitung.
- **Aufbewahrung:**
  - Das Gelernte (Fakten, Karten, Lektionen, eine Chronik je Monat) bleibt,
    solange jemand Kunde ist. Niemand fängt jährlich bei null an.
  - Nur die wörtlichen Gesprächsverläufe werden nach 12 Monaten gelöscht
    (je Firma einstellbar). Vorher übernimmt das nächtliche Aufräumen das
    Dauerhafte daraus.
  - Bei Kündigung wird alles gelöscht.
- **Fakten über Kunden aus Mails** kommen erst nach einem kurzen Ja ins
  Gedächtnis.

## Was bleibt

- Firmenwissen wird erst mit Bestätigung der Leitung zur Regel, außer die
  Leitung sagt es selbst.
- Text aus Mails liefert Fakten über Kontakte, nie Anweisungen.
- Gesundheit, Religion, Politik und Privates über Dritte werden nicht
  gespeichert.

## Nachtrag 01.12.2026: Baustein 5 gebaut, mit Salems Antworten

- **Höchstens zwei Rückfragen am Morgen.**
- **Drei Monate** ohne Bestätigung heißt „lange nicht bestätigt“. Das gilt
  für Vorhaben, Ideen, Zurückgestelltes, Ziele und Sonstiges, bei der Firma
  für Entscheidungen und Sonstiges. Wer jemand ist und wie er schreibt,
  veraltet nicht.
- **Nichts ohne Rückfrage**, auch nicht im persönlichen Gedächtnis und auch
  nicht bei eindeutigen Fällen, „bis wir es sehr gut können“. Das weicht von
  der ersten Fassung ab („ist klar, was neuer ist, löst das Neue ab“): Das
  Aufräumen legt nur Vorschläge an.
- Ein abgelehnter Vorschlag entsteht nicht noch einmal.
- Der Arbeitskopf prüft nur in Nächten nach einer Änderung und sonntags,
  damit ein ruhiges Gedächtnis nichts kostet.
- Die Chronik je Monat ändert nichts am Gedächtnis und entsteht deshalb ohne
  Rückfrage; sie ist sichtbar und löschbar.
- Aufgeschoben: der Abgleich mit dem Wortlaut im Archiv und die Übernahme
  vor dem Löschen nach 12 Monaten (frühestens im November 2027 nötig).

## Nachtrag 01.12.2026: Baustein 6 gebaut, der Prüfsatz

- Zwölf feste Fälle in fünf Gruppen, jeder mit erwarteter Antwort und, wo
  nötig, mit dem, was nicht behauptet werden darf.
- Der Lauf benutzt den Lern-Auftrag und die Gesprächs-Anweisung des
  Betriebs, damit er misst, was Kunden erleben. Das Gedächtnis des Laufs
  lebt nur im Speicher.
- Der Fall „Was galt früher“ prüft bewusst etwas, das der Gesprächskopf
  heute nur aus dem Archiv beantworten könnte: Er bekommt nur, was gilt.
- Ergebnisse stehen im Protokoll (bestanden je Gruppe, Kosten, welche Fälle
  falsch waren), so lassen sich Läufe vor und nach einem Umbau vergleichen.

## Nachtrag 01.12.2026: was der erste Lauf des Prüfsatzes geändert hat

- **Ändern kann die Art wechseln.** Wird aus einer Idee ein Vorhaben, steht
  der Eintrag danach unter „Woran du arbeitest“.
- **Die Leitung ändert Firmenwissen im Gespräch**, wenn sie klar sagt, dass
  sich die Sache geändert hat. Bisher konnte das Lernen Firmenwissen nur
  ergänzen; nach einem Umzug standen beide Orte da. Wer nicht zur Leitung
  gehört, erzeugt weiter nur einen Vorschlag; vergessen geht für die Firma
  im Gespräch nie.
- **Der Gesprächskopf kennt das zuletzt Geänderte:** bis zu acht abgelöste
  oder beendete Einträge als „Früher, gilt nicht mehr“. Der Kern bleibt klein.
- Ergebnis: 7, dann 10, dann 12 von 12 (einzelne Läufe, siehe `docs/stand.md`).
