-- Was Obtru im Hintergrund regelmäßig aus einem Portal holt: der Text der Seiten, die er kennt.
-- Damit beantwortet er Fragen sofort aus dem letzten Stand, statt erst ins Portal zu gehen.
CREATE TABLE portal_staende (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    konto_id uuid NOT NULL REFERENCES konten (id) ON DELETE CASCADE,
    portal text NOT NULL,
    adresse text NOT NULL,
    titel text NOT NULL DEFAULT '',
    text text NOT NULL DEFAULT '',
    geholt_am timestamptz NOT NULL DEFAULT now(),
    UNIQUE (konto_id, portal, adresse)
);
ALTER TABLE portal_staende ENABLE ROW LEVEL SECURITY;
ALTER TABLE portal_staende FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON portal_staende
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE, DELETE ON portal_staende TO obtru_app;
