# 020 Anhänge lesen, Formulare ausfüllen, selbst unterschreiben

**Entschieden (27.11.2026):** Salem wollte die Schritte 1 bis 4 auf einmal:
Anhänge sehen, lesen, Dateien mitschicken, Formulare ausfüllen. Zwei
Grenzen haben wir vorher vereinbart.

- **Sehen:** Mails zeigen ihre Anhänge mit Namen. Gespeichert werden nur
  Name, Art und Größe. Der Inhalt bleibt bei Microsoft.
- **Lesen:** Beim Entwerfen einer Antwort holt Obtru bis zu 4 Anhänge frisch
  von Microsoft (PDF, Bilder, Text, je höchstens 4 MB, zusammen 10 MB,
  PDFs bis 30 Seiten) und gibt sie dem Arbeitskopf. Word und Excel kann er
  noch nicht lesen, er sagt das.
- **Ausfüllen:** Welche Stelle eines Formulars wohin gehört, findet das
  Programm. Es erkennt echte Formularfelder und flache Formulare mit
  Beschriftungen wie „Vorname:“. Die KI sagt nur, welcher Wert in welches
  Feld kommt, und nur, was sie sicher weiß (Name, Firma, heutiges Datum,
  Angaben aus dem Gedächtnis). Geburtsdaten, Adressen, Ausweis-, Steuer-
  oder Kontonummern erfindet sie nie. Was fehlt, steht unter „Offen“.
- **Prüfen:** Das ausgefüllte Formular hängt am Entwurf, mit Vorschau. Jedes
  Feld lässt sich ändern, das Formular wird dann aus dem leeren neu gefüllt.
- **Unterschrift (Grenze 1):** Nur die Person unterschreibt, mit dem Finger
  in Obtru. Das Bild geht nur in dieses eine Formular und wird nicht
  aufbewahrt oder wiederverwendet. Hat ein Formular ein Unterschriftsfeld,
  geht die Mail erst hinaus, wenn unterschrieben ist. Findet Obtru das Feld
  nicht, tippt die Person in der Vorschau auf die Stelle. Erkennt Obtru ein
  Feld fälschlich, sagt die Person „Braucht keine“.
- **Ausweis und Ähnliches (Grenze 2):** Obtru hängt nie von sich aus eine
  Ausweiskopie oder ein anderes persönliches Dokument an. Die Person kann
  selbst Dateien hochladen.
- **Mitschicken:** Ausgefüllte Formulare, eigene Dateien und Anhänge der
  ursprünglichen Mail gehen mit der Antwort hinaus, immer erst nach
  „Senden“. Zusammen höchstens 3 MB, mehr nimmt Microsoft in einem Zug
  nicht an. Nach dem Senden oder Verwerfen werden die Dateien gelöscht.
- **„Anbei“:** Der Arbeitskopf schreibt „anbei“ nur, wenn er wirklich ein
  Formular beilegt. Steht es trotzdem im Text, ohne dass eine Datei
  anhängt, warnt der Entwurf.

**Bibliotheken:** pypdf, pdfplumber, reportlab und pypdfium2. Alle erlauben
die Nutzung in einem verkauften Produkt.

**Noch nicht:** Ankreuzfelder, Word- und Excel-Dateien lesen oder ausfüllen,
eingescannte Formulare ausfüllen (die liest Obtru, füllt sie aber nicht),
Anhänge über 3 MB.
