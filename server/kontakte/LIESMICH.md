# kontakte

Karten für Menschen und Firmen (Entscheidung 037, Baustein 4).

- `ablage.py`: Karten und Fakten (vorliebe, vereinbart, offen, info) mit Zeit wie im Gedächtnis.
  Fakten aus Mails sind Vorschläge und gelten erst nach dem Ja.
- `lernen.py`: nach jedem Gespräch Karten pflegen; `schlage_vor` für Module, die aus Mails lernen.
- `quellen.py`: Bereiche liefern live, was sie zu einem Namen wissen (etwa Händler-Angebote).
  Verdrahtet in `server/app.py`.
- `karte.py`: die Karte als Text, für Gespräch und Mails.
- `gespraech.py`: „Ich schaue mir die Karte von NAME an.“ holt die Karte ins Gespräch.
- `wege.py`: `GET /kontakte`, `GET /kontakte/{id}`, Fakten ändern, beenden, vergessen, annehmen.
