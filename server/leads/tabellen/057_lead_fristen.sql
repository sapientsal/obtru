-- Lead-Recherche (Entscheidung 041), Schritt 5: Fristen an Funden, etwa „Vorvermarktung endet am 25.02.“.
ALTER TABLE lead_funde ADD COLUMN frist date;
ALTER TABLE lead_funde ADD COLUMN frist_was text NOT NULL DEFAULT '' CHECK (char_length(frist_was) <= 200);
