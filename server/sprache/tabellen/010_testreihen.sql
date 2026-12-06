-- Testläufe können zu einer Reihe gehören: dieselben Sätze mit verschiedenen Reglern.
ALTER TABLE sprach_testlaeufe ADD COLUMN reihe uuid;
ALTER TABLE sprach_testlaeufe DROP CONSTRAINT sprach_testlaeufe_status_check;
ALTER TABLE sprach_testlaeufe ADD CONSTRAINT sprach_testlaeufe_status_check
    CHECK (status IN ('wartet', 'laeuft', 'fertig', 'abgebrochen'));
