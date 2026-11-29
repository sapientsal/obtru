# briefing

Das tägliche Briefing (Entscheidung 034). Es kennt keine Branche.

- `quellen.py`: Jeder Bereich meldet eine Quelle an (`registriere_quelle`). Sie
  gibt kurze fertige Sätze (`zeilen`) und die Fakten dazu (`daten`) zurück.
  Verdrahtet wird in `server/app.py`.
- `erstellen.py`: fragt die Quellen, lässt die KI daraus einen kurzen Text zum
  Vorlesen schreiben. Ohne KI entsteht er aus den Sätzen der Quellen.
- `ablage.py`: je Person und Tag ein Briefing, 30 Tage aufgehoben.
- `wege.py`: `GET /briefing`, `POST /briefing/neu`, `POST /briefing/gehoert`.

Ein neuer Bereich (etwa eine andere Branche) schreibt eine Funktion
`briefing(konto) -> Teil | None` und meldet sie in `server/app.py` an.
