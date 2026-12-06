-- Pläne aus dem Gespräch: mehrere Aufträge auf einmal, in Schritte zerlegt und nacheinander abgearbeitet.
-- auftrag ist, was die Person gesagt hat; schritte: [{art, titel, angaben, status, ergebnis}].
CREATE TABLE agent_plaene (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    auftrag text NOT NULL CHECK (char_length(auftrag) BETWEEN 1 AND 2000),
    status text NOT NULL DEFAULT 'laeuft' CHECK (status IN ('laeuft', 'fertig', 'fehler')),
    schritte jsonb NOT NULL DEFAULT '[]',
    erstellt_am timestamptz NOT NULL DEFAULT now(),
    geaendert_am timestamptz NOT NULL DEFAULT now(),
    beendet_am timestamptz
);
CREATE INDEX agent_plaene_person ON agent_plaene (firma_id, konto_id, erstellt_am DESC);
ALTER TABLE agent_plaene ENABLE ROW LEVEL SECURITY;
ALTER TABLE agent_plaene FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON agent_plaene
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON agent_plaene TO obtru_app;
