-- Persönlichere Mails an Händler.
-- ansprechpartner: der Name zur E-Mail-Adresse, wie er im Deal steht (leer bei Adressen wie verkauf@…).
-- unterschrift: wie die Person ihre Mails unterschreibt, je Person.
-- bearbeitet: Die Person hat den Entwurf von Hand geändert. „Neu schreiben“ lässt ihn dann in Ruhe.
ALTER TABLE angebot_haendler ADD COLUMN ansprechpartner text NOT NULL DEFAULT '';
ALTER TABLE angebot_einstellungen ADD COLUMN unterschrift text NOT NULL DEFAULT '';
ALTER TABLE angebot_mails
    ADD COLUMN ansprechpartner text NOT NULL DEFAULT '',
    ADD COLUMN bearbeitet boolean NOT NULL DEFAULT false;
