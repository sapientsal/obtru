-- Gmail als ganzes Postfach (Entscheidung 042): Obtru liest Eingang und Gesendet nur, wenn die Person das selbst einschaltet.
-- Wer Gmail bisher nur für die Händler-Angebote verbunden hat, bleibt ohne dieses Lesen.
ALTER TABLE verbindungen ADD COLUMN postfach boolean NOT NULL DEFAULT false;
