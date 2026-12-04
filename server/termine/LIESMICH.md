# termine

Termine anlegen, verschieben und absagen, immer erst nach dem Ja (Entscheidung 036).

- `gespraech.py`: Der Gesprächskopf sagt „Ich lege dir den Termin hin.“, das Programm
  bereitet den Vorschlag vor, liest ihn vor und stellt ihn zur Freigabe.
- `verstehen.py`: Der Arbeitskopf macht aus dem Gesagten einen Terminwunsch; das
  Programm prüft Zeiten, Adressen und welcher bestehende Termin gemeint ist.
- `kalender.py`: welcher Kalender (Outlook, Google in Teil 2, sonst Datei),
  Überschneidungen, Eintragen über das Werkzeug `termin_eintragen`.
- `ics.py`: der Termin als Datei für jeden Kalender.
- `wege.py`: `GET /termine`, `PUT /termine/{id}`, `POST /termine/{id}/ja|nein`,
  `GET /termine/{id}/datei`.
