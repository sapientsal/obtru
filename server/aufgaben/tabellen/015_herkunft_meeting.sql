-- Aufgaben können jetzt auch aus einem Meeting stammen.
ALTER TABLE aufgaben DROP CONSTRAINT aufgaben_herkunft_check;
ALTER TABLE aufgaben ADD CONSTRAINT aufgaben_herkunft_check
    CHECK (herkunft IN ('getippt', 'gesagt', 'nebenbei', 'meeting'));
