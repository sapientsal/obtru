-- Korrekturen: Was die Person an Obtrus Arbeit geändert oder abgelehnt hat (Entscheidung 037, Baustein 2).
-- Daraus leitet Obtru Lektionen ab, sobald ein Muster erkennbar ist. Nach 90 Tagen werden sie gelöscht;
-- die Lektionen selbst stehen im Gedächtnis.
-- bereich: wo es geschah (mail, haendler_mail, termin, aufgabe). was: geaendert, verworfen, abgelehnt, wunsch.
CREATE TABLE gedaechtnis_korrekturen (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    bereich text NOT NULL CHECK (char_length(bereich) BETWEEN 1 AND 40),
    was text NOT NULL CHECK (was IN ('geaendert', 'verworfen', 'abgelehnt', 'wunsch')),
    vorher text NOT NULL DEFAULT '' CHECK (char_length(vorher) <= 4000),
    nachher text NOT NULL DEFAULT '' CHECK (char_length(nachher) <= 4000),
    worum text NOT NULL DEFAULT '' CHECK (char_length(worum) <= 300),
    verarbeitet_am timestamptz,
    erstellt_am timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX gedaechtnis_korrekturen_person ON gedaechtnis_korrekturen (firma_id, konto_id, erstellt_am DESC);
ALTER TABLE gedaechtnis_korrekturen ENABLE ROW LEVEL SECURITY;
ALTER TABLE gedaechtnis_korrekturen FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON gedaechtnis_korrekturen
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON gedaechtnis_korrekturen TO obtru_app;

-- Lektionen sind Einträge im persönlichen Gedächtnis mit der Herkunft „korrektur“.
ALTER TABLE gedaechtnis DROP CONSTRAINT gedaechtnis_herkunft_check;
ALTER TABLE gedaechtnis ADD CONSTRAINT gedaechtnis_herkunft_check
    CHECK (herkunft IN ('kennenlernen', 'nebenbei', 'gesagt', 'uebernommen', 'getippt', 'meeting', 'korrektur'));
