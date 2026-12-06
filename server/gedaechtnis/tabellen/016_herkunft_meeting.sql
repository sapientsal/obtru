-- Firmenwissen kann jetzt auch aus einem Meeting stammen.
ALTER TABLE gedaechtnis DROP CONSTRAINT gedaechtnis_herkunft_check;
ALTER TABLE gedaechtnis ADD CONSTRAINT gedaechtnis_herkunft_check
    CHECK (herkunft IN ('kennenlernen', 'nebenbei', 'gesagt', 'uebernommen', 'getippt', 'meeting'));
