-- Sprach-Test: kurzer Text je Konto, was der Assistent über die Person weiß.
-- Vorläufer des Gedächtnisses aus Etappe 3.
CREATE TABLE sprach_lage (
    konto_id uuid PRIMARY KEY REFERENCES konten (id) ON DELETE CASCADE,
    firma_id uuid NOT NULL REFERENCES firmen (id) ON DELETE CASCADE,
    text text NOT NULL CHECK (char_length(text) <= 6000),
    geaendert_am timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE sprach_lage ENABLE ROW LEVEL SECURITY;
ALTER TABLE sprach_lage FORCE ROW LEVEL SECURITY;
CREATE POLICY nur_eigene_firma ON sprach_lage
    USING (firma_id = aktuelle_firma()) WITH CHECK (firma_id = aktuelle_firma());
GRANT SELECT, INSERT, UPDATE ON sprach_lage TO obtru_app;
