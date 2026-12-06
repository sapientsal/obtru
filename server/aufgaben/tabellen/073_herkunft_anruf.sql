-- Aufgaben, die aus einem aufgenommenen Kundengespräch stammen (Entscheidung 050): So lässt sich zählen,
-- ob den Folgeschritten aus Anrufen nachgegangen wird.
ALTER TABLE aufgaben DROP CONSTRAINT aufgaben_herkunft_check;
ALTER TABLE aufgaben ADD CONSTRAINT aufgaben_herkunft_check
    CHECK (herkunft IN ('getippt', 'gesagt', 'nebenbei', 'meeting', 'anruf'));
