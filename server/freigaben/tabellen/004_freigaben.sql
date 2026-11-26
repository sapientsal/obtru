-- Freigaben: Was nach außen gehen soll, wartet hier auf das Ja des Menschen.
CREATE TABLE freigaben (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    werkzeug text NOT NULL,
    titel text NOT NULL,
    eingabe jsonb NOT NULL DEFAULT '{}',
    status text NOT NULL DEFAULT 'offen'
        CHECK (status IN ('offen', 'freigegeben', 'abgelehnt', 'ausgefuehrt', 'fehlgeschlagen')),
    ergebnis jsonb,
    erstellt_am timestamptz NOT NULL DEFAULT now(),
    entschieden_am timestamptz
);
CREATE INDEX freigaben_konto ON freigaben (firma_id, konto_id, status);
ALTER TABLE freigaben ENABLE ROW LEVEL SECURITY;
ALTER TABLE freigaben FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON freigaben
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE ON freigaben TO obtru_app;
