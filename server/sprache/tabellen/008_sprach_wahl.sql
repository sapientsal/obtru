-- Was jemand für das Gespräch eingestellt hat: Stimme, Gesprächskopf, Regler.
CREATE TABLE sprach_wahl (
    konto_id uuid PRIMARY KEY REFERENCES konten (id) ON DELETE CASCADE,
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    werte jsonb NOT NULL DEFAULT '{}',
    geaendert_am timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE sprach_wahl ENABLE ROW LEVEL SECURITY;
ALTER TABLE sprach_wahl FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON sprach_wahl
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE ON sprach_wahl TO obtru_app;
