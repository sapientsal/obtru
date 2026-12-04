-- Lead-Recherche (Entscheidung 041), Schritt 7: Handynummer einer zuständigen Person vom Datenanbieter.
-- handy_stand: '' (nicht gefragt), laeuft, gefunden, nichts, fehler. Bleibt aus, bis Test und Rechtsprüfung durch sind.
ALTER TABLE lead_kontakte ADD COLUMN handy text NOT NULL DEFAULT '' CHECK (char_length(handy) <= 40);
ALTER TABLE lead_kontakte ADD COLUMN handy_stand text NOT NULL DEFAULT '' CHECK (handy_stand IN ('', 'laeuft', 'gefunden', 'nichts', 'fehler'));
ALTER TABLE lead_kontakte ADD COLUMN handy_am timestamptz;
