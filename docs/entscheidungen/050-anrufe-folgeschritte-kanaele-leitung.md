# 050 – Anrufe: Folgeschritte vorbereiten, getrennte Kanäle, Übersicht für die Leitung

Stand: 04.12.2026. Ergänzt 049 und ändert dort einen Punkt („Nur für die Person selbst“).

## Warum

Salem am 04.12.: Obtru geht in Richtung Vertrieb mit viel Telefon. Wer telefoniert, soll nach dem Anruf nichts
mehr nachtragen müssen; die Leitung soll sehen, wie die Anrufe laufen und ob den Folgeschritten nachgegangen
wird. Seine Vorgabe: „Coaching soll beim Verkäufer bleiben, aber die Leitung soll Schwächen auch angezeigt
bekommen.“

## Was gilt

- **Folgeschritte werden vorbereitet, nicht ausgeführt.** Die Auswertung nennt, was vereinbart wurde. Ein Schritt
  mit Tag und Uhrzeit wird zum Termin-Vorschlag (`termine.lege_vor`), eine zugesagte Mail zum Entwurf
  (`post.entwirf`). Beides wartet wie immer auf das Ja: eingetragen und gesendet wird erst danach. Aufgaben ohne
  Uhrzeit kommen weiter über die Freigabe der Punkte.
- **Das Programm prüft.** Ein Termin braucht eine lesbare Uhrzeit in der Zukunft, sonst wird er nicht angelegt.
  Eine Mail-Adresse gilt nur, wenn sie im Gespräch fiel oder genau ein Kontakt aus dem Postfach passt; sonst
  bleibt das Feld im Entwurf leer. Höchstens zwei Termine und zwei Mails je Anruf. Wird ein Anruf noch einmal
  ausgewertet, entsteht nichts doppelt.
- **Getrennte Kanäle am Rechner.** Beim Weg „Telefonanlage im Browser“ schickt die App Mikrofon und Tab-Ton als
  zwei Kanäle. Nach dem Anruf wird die Aufnahme je Kanal mitgeschrieben; der Mikrofon-Kanal trägt in der
  Mitschrift gleich den Namen der Person. Damit ist sicher, wer verkauft, und Redeanteil und Fragen stimmen. Die
  Live-Mitschrift hört weiter einen gemischten Kanal. Die Aufnahme am Stück kostet dadurch doppelt.
- **Die Leitung sieht Zahlen und Schwerpunkte, sonst nichts.** `GET /anrufe/team` (nur Inhaber und
  Führungskraft) zeigt je Person: Zahl der Anrufe, Durchschnittsnote und Entwicklung, Ergebnisse, Noten je
  Phase, Redeanteil, Fragen, Umgang mit Einwänden, Folgeaufgaben (erledigt, offen, überfällig, Anrufe ohne
  Freigabe) und daraus errechnete Stärken und Schwächen. Mitschrift, Zitate, Kundennamen und der Coaching-Text
  verlassen den Bereich der Person nicht. Die Schwächen rechnet das Programm aus Noten und Zählwerten, kein
  Modell schreibt über Menschen.
- **Schutz vor Schnellurteilen.** Stärken und Schwächen gibt es erst ab drei ausgewerteten Anrufen im Zeitraum.
  Es gibt keine Rangliste; die Personen stehen nach Namen geordnet.
- **Offen gegenüber den Mitarbeitern.** Auf der Seite „Anrufe“ steht für jeden sichtbar, was die Leitung sieht.
  Jeder Blick der Leitung in die Übersicht steht im Protokoll.
- **Folgeaufgaben sind zählbar.** Aufgaben aus der Freigabe eines Anrufs tragen die Herkunft `anruf`.

## Was wir bewusst nicht tun

- Die Leitung liest keine Mitschrift und kein Coaching und hört keinen Anruf.
- Kein automatisches Eintragen oder Senden nach dem Anruf.
- Keine Rangliste, keine Bewertung einzelner Anrufe für die Leitung.

## Offen

- Rechtliche Prüfung vor dem ersten Kunden: Aufnahme (wie 049) und jetzt auch die Auswertung für die Leitung
  (Datenschutz der Mitarbeiter, je nach Firma Betriebsrat).
- Mit einem echten Telefonat über Aircall oder CloudTalk im Tab ist der Zwei-Kanal-Weg noch nicht geprüft.
