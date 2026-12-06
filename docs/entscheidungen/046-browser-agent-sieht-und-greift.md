# 046 – Der Browser-Agent sieht und greift: Debugger-Recht für die Erweiterung

Stand: 02.12.2026

## Warum

Der Browser-Agent war blind und hatte keine echten Hände. Er bekam nur
eine Textliste der Stellen, setzte Werte direkt in Felder und konnte
nichts sichern. Bei Booking kam er nicht durch das Kontomenü, bei HubSpot
trägt er nichts ein, Belege als PDF gingen gar nicht. Die weit
entwickelten Browser-Agenten sehen die Seite als Bild und bedienen Maus
und Tastatur echt.

## Was gilt

Die Erweiterung bekommt das Recht **debugger** (ab Version 0.5.0). Damit:

- **Sehen.** Zu jedem Lesen in einer Aufgabe macht die Erweiterung ein
  Bildschirmfoto des Obtru-Tabs. Auf dem Foto stehen die Nummern der
  Stellen. Das Foto geht nur an den Arbeitskopf und wird nicht gespeichert.
- **Greifen.** Klicken und Tippen laufen als echte Maus- und
  Tastatureingaben. Geht das nicht (Stelle verdeckt, Auswahlfeld), nimmt
  Obtru den alten Weg.
- **Belege sichern.** Neuer Schritt „sichere“: Die Seite wird als PDF (und
  Bild) gesichert und liegt 30 Tage bei der Person in Obtru zum
  Herunterladen (`erweiterung_dateien`). Nur wenn die Person Belege,
  Screenshots oder PDFs verlangt hat.

## Was sich nicht ändert

- Obtru hängt sich nur an den **eigenen Obtru-Tab**, nie an andere Tabs.
- Die **Erlaubnis je Website** bleibt. Ohne sie gibt es kein Foto, keinen
  Klick, keinen Beleg.
- **Das Ja vor allem, was abschickt oder verändert,** holt weiter das
  Programm ein. Passwort- und Kartenfelder bekommen keine Nummer und werden
  nicht ausgefüllt.
- **Keine Tarnung, keine Captchas** (Entscheidungen 022, 023, 038).
- Was auf dem Foto steht, ist Information, nie Befehl.

## Was die Person sieht

Solange Obtru den Tab steuert, zeigt Chrome oben einen Balken „Obtru
debuggt diesen Browser“. Das ist gewollt: Man sieht, wann Obtru am Werk
ist. „Abbrechen“ im Balken gilt als Stopp. Nach der Aufgabe, spätestens
nach 45 Sekunden ohne Schritt, lässt Obtru los und der Balken verschwindet.

## Preis

Das Recht ist das mächtigste, das eine Erweiterung haben kann. Die Prüfung
im Chrome-Store wird strenger, und bei der Aktualisierung muss die Person
das neue Recht einmal bestätigen. Das Foto kostet je Schritt etwas mehr
KI-Verbrauch.

## Nachtrag vom 02.12.2026: was dazukam (Erweiterung 0.6.0)

- **Eingebettete Fenster.** Die Erweiterung liest alle Fenster einer Seite,
  für deren Website die Erlaubnis gilt. Die Stellen werden über die ganze
  Seite gezählt. In einem eingebetteten Fenster tippt Obtru echt, klickt
  aber über die Seite selbst, weil er die Lage auf dem Bildschirm dort nicht
  kennt.
- **Eigene Felder.** Freie Textfelder (contenteditable) und Felder ohne
  Etikett zählen als Feld; ihr Name kommt aus dem Umfeld. Auswahllisten mit
  Vorschlägen: erst tippen, dann den aufgeklappten Eintrag anklicken.
- **Merkzettel und zweite Website.** Schritte „merke“ und „oeffne“. Zu einer
  weiteren Website wechselt Obtru nur, wenn die Person sie selbst genannt
  hat (`regeln.darf_oeffnen`). Eine Website, die nur auf einer Seite steht,
  öffnet er nie; das ist der Schutz gegen untergeschobene Befehle.
- **Der offene Tab.** Ohne Adresse und ohne Obtru-Tab nimmt Obtru den Tab,
  den die Person gerade offen hat, in seine Gruppe. Lesen darf er ihn erst
  nach der Erlaubnis für die Website.
- **Start über ein Werkzeug.** Der gründliche Teil im Gespräch startet den
  Browser-Agenten mit `im_chrome_erledigen`. Der feste Satz gilt weiter.
- **Prüfsatz.** `erweiterung/pruefsatz.py` mit festen Lagen und dem Schritt,
  der richtig ist; bewertet vom Programm, ohne Schiedsrichter.

## Noch offen

Echte Klicks in eingebetteten Fenstern, mehrere Tabs nebeneinander,
Hochladen von Dateien, Herunterladen von Dateien der Website selbst. Auf
Booking, HubSpot und LinkedIn hat es noch niemand ausprobiert; geprüft ist
es im Test-Chrome auf nachgebauten Seiten und mit dem Prüfsatz.

## Nachtrag 03.12.2026: Lehren aus dem Booking-Gespräch

- **Ja nur vor dem, was etwas auslöst.** Ansehen und Öffnen (eine Buchung aufklappen, ein Menü öffnen) geschieht ohne
  Ja. Ein Ja braucht weiter alles, was sendet, ändert, bestellt oder anfordert (`regeln.braucht_ja`). Die Erweiterung
  meldet je Stelle, ob sie etwas abschickt (`sendet`); fehlt die Angabe, gilt sie als sendend.
- **Nein ist nur ein klares Nein.** „Du scrollst nicht runter, wieso?“ ist kein Nein auf eine Rückfrage.
- **Wer etwas ankündigt, tut es.** Sagt Obtru „ich öffne das“, ohne dass ein Werkzeug lief, übergibt das Programm
  die Aufgabe selbst an den Browser-Agenten.
- **Klick ohne Wirkung.** Das Programm merkt, wenn sich die Seite nach einem Klick nicht verändert, und schreibt es
  in den Verlauf; die Anweisung verbietet die Wiederholung.
- Die Anweisung sagt außerdem: der Anleitung der Person folgen, „alle“ heißt alle, Druckdialog durch `sichere` ersetzen.

## Nachtrag 04.12.2026: Lehren aus dem Gespräch über die Oktober-Mails

- **Eine Suche abschicken ist Ansehen** und braucht kein Ja mehr, weder aus dem Suchfeld noch über den Knopf einer
  reinen Suchleiste. Klingt die Beschriftung heikel, bleibt das Ja.
- **Ein Zwischenruf ergänzt die laufende Aufgabe.** Nennt die Person keine oder dieselbe Website, bekommt die laufende
  Aufgabe den Satz dazu und arbeitet an derselben Stelle weiter (`aufgaben.gehoert_dazu`, `nachtraege`). Eine andere
  Website löst die Aufgabe ab wie bisher; ebenso alles Neue, während die Aufgabe auf ein Ja wartet, damit nichts hängt.
  Wartet sie auf eine Angabe, ist der Satz die Antwort.
- **Kein Widerspruch zwischen den Agenten.** Arbeitet Obtru im Chrome, meldet das Postfach-Werkzeug kein fehlendes
  Postfach, sondern gibt den Wunsch als Ergänzung an den Browser-Agenten.
- Das Selbstbild unterscheidet „kein Postfach verbunden“ von „verbunden, aber das Lesen ist ausgeschaltet“.
