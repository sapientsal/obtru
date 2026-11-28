# 029 Angebotslisten im Gespräch

**Stand:** 28.11.2026 · Brücke vor Etappe 5b

## Entscheidung

- **Obtru kennt den Stand:** Im Wissen des Gesprächskopfs stehen die Listen der
  letzten 7 Tage (KW, Stück, Marken, zu wie vielen Händlern sie passen), die
  Zahl der Händler (und wie viele ohne E-Mail) und wie viele Mails auf das Ja
  warten oder gesendet sind. Nur, wenn es überhaupt Listen oder Händler gibt.
- **Aufträge auf Zuruf**, nach demselben Muster wie bei den Portalen: Der
  Gesprächskopf beginnt seine Antwort mit einem festen Satz, daran erkennt das
  Programm den Auftrag und startet ihn im Hintergrund. Ist er fertig, sagt
  Obtru das Ergebnis von sich aus.
  - „Ich hole die Listen und bereite die Mails vor.“ → Gmail abrufen,
    zuordnen, Entwürfe schreiben.
  - „Ich lese die Händler neu.“ → Händler aus HubSpot lesen.
  - „Ich schreibe die Mails neu.“ → alle Entwürfe neu, außer den von Hand
    geänderten.
  - „Ich öffne dir die Mails.“ → im Gespräch erscheint ein Knopf zu den Mails.
- **Senden geht nicht per Sprache.** Das Ja ist ein Tipp in der App. Ein falsch
  verstandenes Wort darf nicht Dutzende Händler anschreiben.
- **Wünsche:** Beim Schreiben bekommt der Arbeitskopf das Gedächtnis der Person
  und, wenn der Auftrag aus dem Gespräch kam, ihre letzten Sätze daraus. So
  wirkt „Schreib die Mails kürzer“ sofort, auch bevor das Gedächtnis es nach dem
  Gespräch dauerhaft gelernt hat. Zahlen und Fahrzeuge kommen weiter nur aus
  den Fakten.

## Später (Etappe 5b)

Ein Angebote-Agent mit eigenem Tab, dem man bei der Arbeit zuschaut, und
Pläne aus mehreren Schritten per Sprache.

## Nachtrag (0.41.0): einzelne Mails per Sprache

- Obtru kennt im Gespräch die Händler (Marken, Grenzen, Ansprechpartner) und
  die bereitliegenden Entwürfe beim Namen und beantwortet Fragen dazu.
- Neue Aufträge: „Ich passe die Mail an … an.“ (der Schreib-Agent ändert genau
  diese Mail nach dem Gesagten; sie gilt danach als von Hand geändert), „Ich
  lasse … diesmal weg.“ (verworfen), „Ich lese dir die Mail an … vor.“
- Den Händler sucht Obtru auch zu ungefähr gesagten Namen („Allcars“,
  „Moessbauer“, „Jan Lehner“). Passen zwei gleich gut, fragt er nach, statt zu
  raten.
- Senden aus dem Gespräch: „Ich lege dir die Mails zum Senden hin.“ Im
  Gesprächsbild erscheint „… senden?“ mit „Ja, senden“ und „Nein“. Die Liste
  der Mails legt das Programm fest, nicht die KI; das Ja ist ein Tipp.

## Nachtrag (0.44.1): Wenn ein Anruf das Mikrofon belegt

Während eines WhatsApp- oder Telefonanrufs gibt das iPhone das Mikrofon nur dem
Anruf. Safari bekommt dann Stille, auch mit Freigabe. Das lässt sich weder von
einer Webseite noch von einer App umgehen. Obtru erkennt das jetzt (Spur stumm,
Ton „unterbrochen“ oder gar kein Signal), sagt es im Gesprächsbild und öffnet
ein Feld zum Tippen. Getippte Sätze zählen im Gespräch wie gesprochene, auch
für Aufträge und Pläne. Lässt sich das Mikrofon gar nicht öffnen, läuft das
Gespräch schriftlich weiter. Ein Gespräch kann auch mit einem getippten Satz
beginnen. Einen Anruf mithören geht nur am Rechner (Mithören → vom Rechner).
