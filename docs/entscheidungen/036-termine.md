# 036 Termine anlegen, ändern und absagen

**Stand:** 30.11.2026 · Schritt 5 aus Entscheidung 031 · 0.55.0 (Teil 1), 0.56.0 (Teil 2: Google Kalender)

## Was gilt

- **Per Sprache:** Will die Person einen Termin anlegen, verschieben oder
  absagen, sagt der Gesprächskopf nur den festen Satz „Ich lege dir den Termin
  hin.“. Das Programm macht daraus einen Vorschlag (`server/termine`).
  - Der Arbeitskopf liest das Gesagte, das Datum, die kommenden Termine und die
    bekannten Kontakte. Er rät keine Adressen.
  - Das Programm prüft Zeiten und Adressen und welcher bestehende Termin gemeint
    ist. Fehlt etwas, fragt Obtru nach.
- **Nichts ohne Ja:** Eingetragen wird nur über das Werkzeug
  `termin_eintragen` (Kopie der Vorlage), also erst nach der Freigabe. Vor dem
  Ja lässt sich die Zeit ändern. Die Freigabe wird dann neu gestellt, damit sie
  stimmt.
- **Überschneidungen** mit bestehenden Terminen sagt Obtru an und zeigt sie auf
  der Karte.
- **Austauschbare Kalender:** Ein Adapter je Kalender trägt ein.
  - Outlook über Microsoft Graph (`anbieter/microsoft_kalender.py`). Das Recht
    wurde von `Calendars.Read` auf `Calendars.ReadWrite` erweitert. Wer früher
    verbunden hat, liest weiter und verbindet für das Eintragen einmal neu.
  - Hat ein Termin Teilnehmer, verschickt der Kalender selbst die Einladung oder
    die Absage. Das steht im Titel der Freigabe.
  - Ohne verbundenen Kalender liegt ein neuer Termin als **Kalenderdatei (.ics)**
    bereit, die jeder Kalender mit einem Tipp übernimmt. Ändern und Absagen
    gehen nur mit verbundenem Kalender.
- **Google Kalender (Teil 2, 0.56.0):** eigene Anbindung `google_kalender`
  mit Anmeldung bei Google (`anbieter/google_kalender.py`, Recht
  `calendar.events`). Die Termine werden alle 15 Minuten geholt und landen bei
  den anderen Terminen (`post/google_termine.py`). So sehen Briefing, Gespräch
  und Überschneidungsprüfung sie. Ist auch Outlook verbunden, hat Outlook
  Vorrang. Einrichtung: `docs/google.md`.
- **Warum nicht das Gmail-App-Passwort:** Es reicht dafür nicht.
  Google erlaubt Kalender nur mit der Anmeldung bei Google (OAuth). Dafür braucht
  es einmalig ein Google-Cloud-Projekt:
  - Bei einer eigenen Google-Workspace-Firma geht es „intern“ ohne Prüfung.
  - Für fremde Firmen prüft Google die App.
  - Im Testmodus laufen die Anmeldungen nach 7 Tagen ab.
