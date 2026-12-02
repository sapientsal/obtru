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

## Noch offen

Eingebettete Fenster (iframes) und eigene Auswahllisten, mehrere Tabs mit
Merkzettel, ein Prüfsatz mit echten Aufgaben, Start über ein Werkzeug statt
über den festen Satz. Geprüft ist das Neue bisher nur im Test-Chrome auf
der eigenen Seite, nicht auf Booking oder HubSpot.
