-- Zeit und Herkunft im Gedächtnis (Entscheidung 037, Baustein 1).
-- gilt_seit: seit wann es so ist. galt_bis: leer, solange es gilt; sonst wann es abgelöst oder beendet wurde.
-- abgeloest_durch: die neue Fassung, wenn sich etwas geändert hat. Die alte bleibt als „früher“ sichtbar.
-- bestaetigt_am: wann es zuletzt gesagt oder bestätigt wurde. quelle: woher Obtru es weiß, etwa „Gespräch vom 28.11.2026“.
ALTER TABLE gedaechtnis ADD COLUMN gilt_seit timestamptz NOT NULL DEFAULT now();
ALTER TABLE gedaechtnis ADD COLUMN galt_bis timestamptz;
ALTER TABLE gedaechtnis ADD COLUMN abgeloest_durch uuid REFERENCES gedaechtnis (id) ON DELETE SET NULL;
ALTER TABLE gedaechtnis ADD COLUMN bestaetigt_am timestamptz NOT NULL DEFAULT now();
ALTER TABLE gedaechtnis ADD COLUMN quelle text NOT NULL DEFAULT '' CHECK (char_length(quelle) <= 120);
UPDATE gedaechtnis SET gilt_seit = erstellt_am, bestaetigt_am = geaendert_am;
CREATE INDEX gedaechtnis_gilt ON gedaechtnis (firma_id, konto_id) WHERE galt_bis IS NULL;
