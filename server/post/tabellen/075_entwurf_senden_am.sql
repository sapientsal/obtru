-- Geplantes Senden (Entscheidung 052): Die Person sagt jetzt Ja und nennt den Zeitpunkt. Bis dahin wartet der Entwurf.
ALTER TABLE post_entwuerfe ADD COLUMN senden_am timestamptz;
CREATE INDEX post_entwuerfe_geplant ON post_entwuerfe (senden_am) WHERE senden_am IS NOT NULL;
