# 039 Eine Testfirma mit ihren Daten übergeben

**Stand:** 30.11.2026

Omar hat in der „Testfirma Autohandel“ Gmail verbunden, Listen geholt und
mit Obtru gesprochen. Damit er echte Mails senden darf, braucht er ein
eigenes Konto. Testkonten dürfen nichts nach außen schicken.

## Entscheidung

- Auf der Admin-Seite gibt es unter „Firma einladen“ die Wahl „Testfirma
  übergeben, mit allen Daten“.
- Das Inhaber-Konto bekommt Name und E-Mail der Person. Es ist danach kein
  Testkonto mehr. Die Person legt ihr Passwort über den Einladungslink selbst
  fest; niemand sonst kennt es.
- Alles bleibt erhalten: Anbindungen, Listen, Gedächtnis, Archiv.
- Die übrigen Testkonten der Firma werden abgeschaltet, alle Anmeldungen
  beendet. Über die Testkonten kommt niemand mehr an die Daten.
- Die Firma bekommt einen neuen Namen und die Grenzen einer eingeladenen
  Firma. Beim nächsten Start legt der Server eine frische, leere Testfirma
  mit dem alten Namen an.
- Name und E-Mail der Person gibt der Admin auf der Seite ein. Sie stehen
  nicht im Code und nicht im Repo.

## Offen

Die Admin-Seite ist noch über den Knopf bei den Testkonten erreichbar. Das
schließen wir in Schritt 7 (Absicherung), bevor weitere echte Kunden kommen.
