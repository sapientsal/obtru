# 044 Mehrere Postfächer je Person

**Stand:** 01.12.2026 · mit Salem besprochen und entschieden

## Anlass

Fast jeder hat mehr als eine Mail-Adresse: eine geschäftliche und eine
private, oder mehrere geschäftliche. Bisher ging je Person genau ein Outlook
und ein Gmail.

## Entscheidung

- **Mehrere Postfächer je Dienst**, bis zu fünf Outlook und fünf Gmail je
  Person. Jedes bekommt einen Namen („Geschäftlich“, „Vertrieb“, „Privat“)
  und kann als **privat** gekennzeichnet werden. Das entscheidet die Person.
- **Das erste bleibt das Hauptpostfach.** Alles, was nur „das Outlook“ oder
  „das Gmail“ der Person kennt (Händler-Angebote, Termine eintragen), nutzt
  weiter das Hauptpostfach. Wird es getrennt, rückt das älteste weitere nach.
- **Dieselbe Adresse noch einmal verbinden** erneuert ihr Postfach und legt
  kein zweites an.
- **Jede Mail, jeder Termin und jeder Entwurf weiß, zu welchem Postfach er
  gehört.** Trennt man ein Postfach, verschwinden nur seine Mails und
  Termine; offene Entwürfe daraus werden verworfen, samt Freigabe.
- **Antworten gehen aus dem Postfach, in dem die Mail ankam.** Das lässt
  sich nicht umstellen. Eine neue Mail geht aus dem gewählten Postfach, sonst
  aus dem ersten, das nicht privat ist.
- **Privat heißt:** Am privaten Postfach steht überall „privat“. Beim
  Mitdenken misst Obtru Privates nicht an Zielen und Regeln der Firma und
  schlägt daraus nichts für die Firma vor. Eine Mail aus dem privaten
  Postfach schreibt er als Privatperson, ohne Firmennamen und Funktion. Neue
  Mails schreibt er nicht von dort, außer die Person wählt es.
- **Ein gestörtes Postfach hält die anderen nicht auf.** Der Fehler steht an
  seiner Verbindung.
- Mit nur einem Postfach sieht alles aus wie bisher: kein Name an den Mails.

## Wie es gebaut ist

- `verbindungen` hat `fach` (leer beim Hauptpostfach), `bezeichnung` und
  `privat`. `post_mails`, `post_termine` und `post_entwuerfe` haben
  `verbindung_id`.
- Gmail zählt Mails je Postfach. Mails aus einem weiteren Gmail tragen
  deshalb ein Kürzel an ihrer Kennung (`gmail:eingang:8@1a2b3c4d`).
- Welches Postfach wozu gehört, steht an einer Stelle: `server/post/faecher.py`.

## Grenzen

- Mails sah schon immer nur die Person selbst. „Privat“ ändert daran nichts,
  es steuert, was Obtru daraus macht.
- Neue Termine trägt Obtru weiter in den Kalender des Hauptpostfachs ein.
- Im Gespräch lässt sich das Postfach für eine neue Mail noch nicht nennen
  („schreib das von meiner privaten Adresse“); gewählt wird am Entwurf.
- Händler-Angebote nutzen nur das Haupt-Gmail.
- Der Google Kalender bleibt einer je Person.

## Nebenbei gefunden und behoben

Seit dem ersten Bau löschte jeder Abruf der Termine (alle fünf Minuten) alle
Mail-Entwürfe der Person. Entwürfe, die auf das Ja warteten, verschwanden so.
Behoben in derselben Version.
