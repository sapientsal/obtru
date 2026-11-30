# 042 Immer aktuell im Gespräch

**Stand:** 01.12.2026 · von Salem gemeldet und entschieden

## Anlass

Salem bekam eine Mail von Dirk, und Obtru kannte sie zehn Minuten später im
Gespräch nicht. Auf „refresh mal die Mails“ sagte er, das könne er nicht.
Drei Ursachen: Das Postfach wurde nur alle 15 Minuten abgeholt. Das Wissen
des Gesprächskopfs wurde nur beim Start des Gesprächs geladen. Und im
Gespräch gab es keinen Weg, das Abholen auszulösen. Außerdem kannte er nur
Mails, die auf eine Antwort warten, nicht einfach die neuesten.

## Entscheidung

Es gilt für **alles**, was Obtru weiß oder von außen holt, nicht nur für
Mails, und für jeden Kunden:

- **Nach jeder Antwort** liest Obtru sein Wissen neu aus der Datenbank
  (`sprache/frisch.py`). Was eben gespeichert wurde oder im Hintergrund
  ankam, kennt er bei der nächsten Frage.
- **Beim Start jedes Gesprächs** laufen die Takt-Läufe der Person sofort
  (Postfach, Kalender, Portale, Vertriebszahlen, Angebote), ohne die
  Begrüßung aufzuhalten. Was in den letzten drei Minuten lief, läuft dabei
  nicht noch einmal.
- **Auf Zuruf** („schau nach neuen Mails“, „aktualisier mal“, „refresh“):
  Der Gesprächskopf sagt „Ich schaue nach, was es Neues gibt.“, das Programm
  holt alles neu (`auftraege.frische_auf`) und Obtru sagt, was sich geändert
  hat. Das ist der Unterschied im Wissen vorher und nachher, also für jeden
  Bereich gleich. Was länger als 25 Sekunden braucht (etwa ein Portal),
  arbeitet weiter, und Obtru sagt das.
- **Neueste Mails** der letzten 24 Stunden stehen im Wissen, auch wenn sie
  keine Antwort brauchen.
- Das Postfach wird im Hintergrund alle 5 statt 15 Minuten abgeholt.

Ein neuer Bereich muss dafür nichts Eigenes bauen: Er meldet wie bisher
seinen Takt-Lauf an und liefert sein Wissen als Text.

## Grenzen

- „Sofort“ heißt wenige Sekunden nach dem Zuruf, nicht in dem Augenblick, in
  dem eine Mail eintrifft. Eine Zustellung durch den Mail-Anbieter selbst
  (Push) wäre der nächste Schritt und steht unter „Ideen für später“.
- Die Seiten der App laden weiter beim Öffnen; sie aktualisieren sich nicht
  von selbst, während man sie ansieht.

## Nachtrag (01.12.2026): Gmail als ganzes Postfach

Obtru liest jetzt auch ein Gmail-Postfach (Eingang und Gesendet), bewertet die
Mails wie bei Outlook, kennt sie im Gespräch und im Briefing, liest für eine
Antwort den Text und die Anhänge frisch aus Gmail und sendet die Antwort nach
dem Ja im selben Faden (`server/post/gmailfach.py`, `anbieter/gmail.py`).

- **Nur mit ausdrücklichem Einschalten.** Wer Gmail schon für die
  Händler-Angebote verbunden hat (Omar), wird nicht ungefragt mitgelesen. Den
  Haken „Obtru darf mein Gmail-Postfach lesen“ setzt jede Person selbst unter
  Anbindungen → Gmail. Beim Ausschalten oder Trennen wird alles gelöscht, was
  aus Gmail gelesen wurde.
- Gespeichert wird wie bei Outlook nur das Nötige: Absender, Betreff, Zeit,
  eine kurze Zusammenfassung, Namen der Anhänge.
- Outlook und Gmail können gleichzeitig verbunden sein. Eine Antwort geht
  über das Postfach, in dem die Mail liegt. Eine neue Mail geht über Outlook,
  und über Gmail nur, wenn Outlook nicht verbunden ist.
- Geprüft nur mit Tests und einem nachgestellten Postfach, nicht mit einem
  echten Gmail-Konto.
