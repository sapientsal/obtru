# 049 – Anrufe direkt in Obtru aufnehmen und auswerten

Stand: 04.12.2026

## Warum

Etappe 3 der Vertriebs-Richtung (Salem, 04.12.): Wer am Telefon verkauft,
startet die Aufnahme selbst in Obtru und bekommt danach eine vollständige
Auswertung: was gut lief, was besser geht, was für ein Kunde das war und was
daraus folgt. Keine hochgeladenen Aufnahmen, keine Anbindung an eine
Telefonanlage als Voraussetzung.

## Was gilt

- **Ein Anruf läuft wie ein Meeting.** Aufnahme, Mitschrift, Trennen der
  Stimmen am Stück, Punkte und Freigabe kommen aus `server/meetings`
  (Art `anruf`). Der Ton wird nach der Auswertung gelöscht, es bleibt die
  Mitschrift. Zwei Wege: Telefon auf Lautsprecher neben dem Gerät (Mikrofon)
  oder Telefonanlage im Browser (Mikrofon und Ton des Tabs).
- **Die Auswertung ist ein eigener Bereich** (`server/anrufe`). Sie entsteht
  nach dem Sortieren und enthält: Zusammenfassung, Ergebnis, Kundenart (Typ,
  Rolle, Interesse, Begründung, Umgang), Stimmung, Bedarf, Noten für fünf
  Phasen (Einstieg, Bedarf, Nutzen, Einwände, Abschluss), jeden Einwand mit
  Bewertung und einem besseren Satz, Kaufsignale, bis zu drei Stärken, bis zu
  drei Verbesserungen mit Beispielsatz, den einen Satz fürs nächste Mal,
  Vorbereitung fürs nächste Gespräch und eine Gesamtnote.
- **Das Programm zählt und prüft selbst.** Redeanteil, Zahl der Fragen und
  längster Monolog rechnet das Programm aus der Mitschrift. Jedes Zitat wird
  gegen die Mitschrift geprüft; steht es dort nicht, fällt es weg. Lässt sich
  nicht sicher sagen, welche Stimme die Person ist, gibt es keine Zahlen über
  sie.
- **Nur für die Person selbst.** Mitschrift und Auswertung sieht nur, wer
  telefoniert hat. Geändert durch Entscheidung 050: Die Leitung sieht daraus
  Zahlen und errechnete Schwerpunkte je Person, aber weder Wortlaut noch
  Coaching-Text.
- **Folgeschritte brauchen das Ja.** Was nach dem Anruf zu tun ist, liegt wie
  bei Meetings zur Freigabe bereit und wird erst danach zu Aufgaben.
- **Einwilligung.** Aufgenommen wird nur, wenn der Gesprächspartner Bescheid
  weiß. Die App verlangt vor dem Start die Bestätigung der Person. Das
  ersetzt keine rechtliche Prüfung; die steht vor dem ersten Kunden aus.
- **Messen statt glauben.** `server/anrufe/probe.py` lässt Beispiel-Anrufe
  gegen das echte Modell laufen und prüft feste Erwartungen (wer verkauft,
  Ergebnis, Kundenart, Einwände, Noten).

## Was wir bewusst nicht tun

- Keine heimliche Aufnahme, kein Mitschneiden über die Telefonanlage ohne
  Wissen der Person.
- Kein Hochladen fremder Aufnahmen.
- Keine Rangliste der Mitarbeiter.
