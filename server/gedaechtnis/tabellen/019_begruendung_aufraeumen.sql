-- Alte Begründungen klangen wie interne Notizen („Der Mensch stellt sich selbst vor.“). Sie werden geleert.
-- Die Einträge selbst bleiben unverändert.
UPDATE gedaechtnis SET begruendung = '' WHERE begruendung ILIKE '%der mensch%';
