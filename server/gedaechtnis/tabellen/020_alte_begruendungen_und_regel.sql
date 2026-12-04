-- Alle bisherigen Begründungen stammen aus der alten Anweisung und lesen sich wie interne Notizen
-- („vom Menschen genannt“). Sie werden geleert. Die Einträge selbst bleiben.
UPDATE gedaechtnis SET begruendung = '' WHERE begruendung <> '';

-- Entscheidung 016 gilt auch für das, was schon wartet: Was die Leitung ausdrücklich gesagt oder selbst
-- geschrieben hat, gilt für die Firma sofort und muss nicht mehr bestätigt werden.
UPDATE gedaechtnis g SET status = 'gilt', geaendert_am = now()
FROM konten k
WHERE k.id = g.von_konto_id AND k.rolle IN ('inhaber', 'fuehrungskraft')
  AND g.bereich = 'firma' AND g.status = 'vorschlag'
  AND g.herkunft IN ('gesagt', 'kennenlernen', 'uebernommen', 'getippt');
